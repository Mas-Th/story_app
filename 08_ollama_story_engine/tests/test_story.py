import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Series, Chapter, Review, Plan, Memory, process, project, ROOT
from quality import check
from intake import read_job
from pydantic import ValidationError


class Story(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.s = Series(
            id="abc", title="Tựa", idea="Tìm người", style="Ngắn", chapters=1, words=80
        )
        self.m = Memory(self.folder)
        self.addCleanup(self.m.db.close)
        self.m.model = "test"
        self.m.model_id = "model1"
        self.c = Chapter(
            title="Trở lại",
            scenes=[
                dict(text="Một lần về quê. " * 10, visual="Bờ sông"),
                dict(text="Ai ở trên đò? " * 10, visual="Con đò"),
            ],
            summary="Đi đò",
            unresolved="Không",
        )

    def test_init_empty_only(self):
        from create_series import create
        args = ("111_test", "Tựa", "Tìm", "Ngắn", 1, 80, "test")
        dest = self.folder / "NOI_DUNG" / args[0]
        dest.mkdir(parents=True)
        with patch("create_series.ROOT", self.folder / "engine"):
            with self.assertRaises(ValueError):
                create(*args)
            alias = dest.parent / "111_alias"
            alias.symlink_to(dest, target_is_directory=True)
            with self.assertRaises(ValueError):
                create(*args, use_empty=True)
            alias.unlink()
            create(*args, use_empty=True)
            self.assertTrue((dest / "series.json").is_file())
            with self.assertRaises(ValueError):
                create(*args, use_empty=True)

    def test_folder(self):
        with self.assertRaises(ValueError):
            project(ROOT)

    def test_bad_id(self):
        with self.assertRaises(ValidationError):
            Series.model_validate(self.s.model_dump() | dict(id="../x"))

    def test_repeat(self):
        self.assertTrue(check(self.c, self.s, [self.c]))

    def test_tampering(self):
        self.m.save("chapter", "abc", self.c, {})
        with self.m.db:
            self.m.db.execute("UPDATE receipt SET value='{}'")
        with self.assertRaises(ValueError):
            self.m.read("chapter", "abc", Chapter)

    @patch("memory.available", return_value=16)
    @patch("memory.generate")
    def test_resume(self, generate, _):
        plan = Plan(
            world=dict(place_time="Xưa", constraints="Thật"),
            characters=[dict(name="Nam", role_and_goal="Tìm", relationship="Bạn")],
            opening="A",
            turning_point="B",
            ending="C",
        )
        generate.side_effect = [
            (v, dict(eval_count=1))
            for v in (plan, self.c, Review(issues=[], verdict="Đạt"))
        ]
        process(self.folder, self.s, self.m, None)
        process(self.folder, self.s, self.m, None)
        self.assertEqual(generate.call_count, 3)
        job = read_job(self.folder / "jobs/abc-0001.json")
        self.assertEqual(len(job.scenes), 2)
        self.assertEqual(job.scenes[0].brief, "Bờ sông")
        self.m.model_id = "new"
        with self.assertRaises(ValueError):
            process(self.folder, self.s, self.m, None)

    def test_create_and_separation(self):
        from create_series import create

        with patch("create_series.ROOT", self.folder / "08_ollama_story_engine"):
            args = ("Tựa", "Ý tưởng", "Văn kể", 2, 120, "qwen3:8b")
            with self.assertRaises(ValueError):
                create("08_tap", *args)
            create("15_song", *args)
            self.assertTrue((self.folder / "NOI_DUNG/15_song/series.json").exists())
            with self.assertRaises(ValueError):
                create("15_tap", *args)

    def test_real_queue_isolated(self):
        from dispatch import validate_jobs
        from export_story import export
        from checkpoint import write
        import batch

        dest = self.folder / "chapters/0001"
        dest.mkdir(parents=True)
        write(dest / "final.json", self.c.model_dump())
        self.m.save("0001-final", "abc", self.c, {})
        path = export(self.folder, self.s, 1, self.c)
        self.assertEqual(validate_jobs(self.folder, self.s, self.m), [path])
        with patch.object(batch, "DATA", self.folder / "sandbox"):
            db = batch.open_db()
            self.addCleanup(db.close)
            with db:
                self.assertTrue(batch.enqueue(db, path))
                self.assertFalse(batch.enqueue(db, path))
            token = batch.begin(db)
            self.assertEqual(batch.report(db, token)["counts"], dict(script=1))
        path.write_text(path.read_text().replace("Trở lại", "Đổi tên"))
        with self.assertRaises(ValueError):
            validate_jobs(self.folder, self.s, self.m)

    def test_retry_partial_response(self):
        import local_model

        ok = dict(
            model="test",
            done=True,
            done_reason="stop",
            message=dict(content=self.c.model_dump_json()),
        )
        with (
            patch.object(
                local_model,
                "request",
                side_effect=[dict(ok, done=False), dict(ok, model="bad"), ok],
            ),
            patch.object(local_model.time, "sleep"),
        ):
            c, m = local_model.generate("test", "viết", Chapter)
            self.assertEqual(c, self.c)
            self.assertEqual(m["attempt"], 3)

    def test_approval(self):
        from dispatch import handoff
        from export_story import export
        from checkpoint import write

        chapter = self.folder / "chapters/0001"
        chapter.mkdir(parents=True)
        self.m.save("0001-final", "key", self.c, {})
        write(chapter / "final.json", self.c.model_dump())
        export(self.folder, self.s, 1, self.c)
        with self.assertRaises(ValueError):
            handoff(self.folder, self.s, self.m, None, "enqueue")
        write(chapter / "proposed.json", self.c.model_dump() | dict(title="Tựa mới"))
        handoff(self.folder, self.s, self.m, None, "approve")
        self.assertIn("Tựa mới", (self.folder / "approved/story.md").read_text())
        handoff(self.folder, self.s, self.m, None, "check")
        (self.folder / "approved/story.md").write_text("x")
        with self.assertRaises(ValueError):
            handoff(self.folder, self.s, self.m, None, "check")
