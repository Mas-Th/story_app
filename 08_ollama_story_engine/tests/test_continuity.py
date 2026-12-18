import json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import Series, Chapter, Memory, Plan, roll
from checkpoint import write
from continuity import Beat, Ledger, Decision, transition, audit


class RollingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.m = Memory(self.root)
        self.m.model_id = "abc"
        self.m.model = "test"
        self.addCleanup(self.m.db.close)
        self.s = Series(
            id="abc", title="Tên", idea="Tìm", style="Gọn", chapters=2, words=80
        )
        self.c = Chapter(
            title="Đêm",
            scenes=[
                dict(text="Một đêm mưa. " * 11, visual="Cửa"),
                dict(text="Đèn ngoài cửa. " * 10, visual="Đèn"),
            ],
            summary="Mưa",
            unresolved="Ai?",
        )
        self.plan = Plan(
            world=dict(place_time="Xưa", constraints="Thực"),
            characters=[dict(name="An", role_and_goal="Tìm", relationship="Chị")],
            opening="Mở",
            turning_point="Nút",
            ending="Kết",
        )
        write(self.root / "outline.json", self.plan.model_dump())
        self.beats = [
            dict(
                beat="Trời mưa",
                need=["mưa"],
                open={"đèn": "Ai?"},
                set={"An.tay": "đau"},
            ),
            dict(beat="Tìm", requires={"An.tay": "đau"}, close=["đèn"]),
        ]
        write(self.root / "arc.json", self.beats)

    def test_invalid_history(self):
        with self.assertRaises(ValueError):
            transition({}, {}, Beat(beat="A", requires={"An.tay": "đau"}), 2, False)
        with self.assertRaises(ValueError):
            transition({}, {}, Beat(beat="B", close=["x"]), 3, True)
        with self.assertRaises(ValueError):
            transition({}, {}, Beat(beat="C", open={"x": "Ai?"}), 3, True)

    def test_voice_assignment(self):
        from export_story import make_job
        c = self.c.model_copy(deep=True)
        c.scenes[0].text = "Gió nổi.\n— Dừng xe!"
        self.assertNotIn("speed", make_job(self.root, self.s, 1, c).scenes[0].model_dump())
        cast = {"kể": dict(voice_id="Quỳnh Anh", speed=1.4),
                "An": dict(voice_id="Minh Quân", speed=1.2)}
        for roles in ([], ["An", "An"], ["Sai"]):
            write(self.root / "voices.json", dict(cast=cast, dialogue={"1": roles}))
            with self.assertRaises(ValueError):
                make_job(self.root, self.s, 1, c)
        write(self.root / "voices.json", dict(cast=cast, dialogue={"1": ["An"]}))
        shots = make_job(self.root, self.s, 1, c).scenes
        self.assertEqual([(s.voice_id, s.speed) for s in shots],
                         [("Quỳnh Anh", 1.4), ("Minh Quân", 1.2), ("Quỳnh Anh", 1.4)])
        self.assertEqual(shots[1].text, "Dừng xe!")

    def test_search_old_and_hide_future(self):
        ledger = Ledger(self.m)
        for i in range(1, 13):
            c = self.c.model_copy(
                update={"summary": "Mực tím" if i in (2, 11) else "Sóng"}
            )
            ledger.commit(
                i,
                Beat(beat="Tìm"),
                str(i) * 64,
                Decision(request="0" * 64, notes="Đọc", chapter=c),
            )
        replay = Ledger(self.m)
        result = replay.packet(10, Beat(beat="A", recall=["muc tim"]))
        self.assertEqual([n for n, _ in result["references"]], [2])

    @patch("memory.available", return_value=15)
    @patch("memory.generate")
    def test_gate(self, gen, _):
        gen.return_value = (self.c, dict(eval_count=10))
        self.assertEqual(roll(self.root, self.s, self.m), "awaiting_editor")
        dest = self.root / "chapters/0001"
        self.assertFalse((self.root / "jobs").exists())
        ticket = json.loads((dest / "handoff.json").read_text())["request"]
        decision = dict(request="0" * 64, notes="Đã sửa", chapter=self.c.model_dump())
        write(dest / "editor.json", decision)
        with self.assertRaises(ValueError):
            roll(self.root, self.s, self.m)
        decision["request"] = ticket
        write(dest / "editor.json", decision)
        roll(self.root, self.s, self.m, 1)
        roll(self.root, self.s, self.m, 1, True)
        self.assertEqual(gen.call_count, 1)
        self.assertEqual(
            self.m.db.execute("SELECT count(*) FROM ledger").fetchone()[0], 1
        )
        decision["notes"] = "đổi"
        write(dest / "editor.json", decision)
        with self.assertRaises(ValueError):
            roll(self.root, self.s, self.m, 1, True)

    def test_audit(self):
        a = audit(self.c, Beat(beat="X", need=["ĐÈN", "tím"], avoid=["Mưa"]))
        self.assertEqual(a["missing"], ["tím"])
        self.assertEqual(a["forbidden"], ["Mưa"])

    def test_injury_guard(self):
        from character_rules import Guard, violations

        g = Guard(
            when={"An.tay": "đau"}, actor="An", forbid=["dùng tay trái"], reason="Đau"
        )
        self.c.scenes[0].text = "An dùng tay trái cầm bút."
        self.assertTrue(violations(self.c, {"An.tay": "đau"}, [g]))
        self.assertFalse(violations(self.c, {"An.tay": "khỏi"}, [g]))

    def test_time_travel(self):
        from lookup import lookup

        ledger = Ledger(self.m)
        for i in [1, 2]:
            ledger.commit(
                i,
                Beat(beat="Đến", set={"An.ở": str(i)}),
                "t",
                Decision(request="1" * 64, notes="Sửa", chapter=self.c),
            )
        result = lookup(self.m, 1, "mua")
        self.assertEqual(result["states"], {"An.ở": "1"})
        self.assertEqual(len(result["matches"]), 1)
        with self.m.db:
            self.m.db.execute("UPDATE ledger SET parent='sai' WHERE n=2")
        with self.assertRaises(ValueError):
            lookup(self.m)

    def test_extend(self):
        from arc_setup import prepare, extend

        (self.root / "arc.json").rename(self.root / "sample.json")
        prepare(self.root, self.s, self.m)
        p = self.root / "beat-0001.json"
        with self.assertRaises(ValueError):
            extend(self.root, self.s, self.m)
        data = json.loads(p.read_text())
        data["next"] = self.beats[0]
        write(p, data)
        extend(self.root, self.s, self.m)
        self.assertEqual(len(json.loads((self.root / "arc.json").read_text())), 1)
        with self.assertRaises(ValueError):
            extend(self.root, self.s, self.m)
