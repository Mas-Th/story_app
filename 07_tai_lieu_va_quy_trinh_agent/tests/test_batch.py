import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import batch
from intake import read_job


class QueueTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.job = self.root / "chuong-01.txt"
        self.job.write_text("# Khởi hành\nSớm mai.\nGió về.")
        override = patch.object(batch, "DATA", self.root / "data")
        override.start()
        self.addCleanup(override.stop)
        self.db = batch.open_db()
        self.addCleanup(self.db.close)

    def test_text(self):
        job = read_job(self.job)
        self.assertEqual([s.id for s in job.scenes], ["001", "002"])
        self.assertEqual(job.scenes[0].title, "Khởi hành")

    def test_lock_and_resume(self):
        with self.db:
            self.assertTrue(batch.enqueue(self.db, self.job))
            self.assertFalse(batch.enqueue(self.db, self.job))
        token = batch.begin(self.db)
        self.assertEqual(batch.report(self.db, token)["next"], "script")
        self.assertFalse(batch.enqueue(self.db, self.job))
        self.job.write_text("Khác")
        with self.assertRaises(ValueError):
            batch.enqueue(self.db, self.job)
        with self.assertRaises(ValueError):
            batch.advance(self.db, token, "render")

    def test_completed_version_deduplication(self):
        with self.db:
            self.assertTrue(batch.enqueue(self.db, self.job))
            self.db.execute("UPDATE jobs SET stage='done'")
            self.assertFalse(batch.enqueue(self.db, self.job))
            self.assertEqual(self.db.execute("SELECT count(*) FROM jobs").fetchone()[0], 1)
            self.job.write_text("# Khởi hành\nNội dung mới.")
            self.assertTrue(batch.enqueue(self.db, self.job))
            self.db.execute("UPDATE jobs SET stage='failed' WHERE stage='queued'")
            self.assertTrue(batch.enqueue(self.db, self.job))

    def test_not_found(self):
        with self.assertRaises(ValueError):
            batch.report(self.db, "missing")
        with self.assertRaises(ValueError):
            batch.begin(self.db)

    def test_limit(self):
        with patch.object(batch, "available", return_value=2):
            self.assertEqual(batch.limit("render"), 1)

    def test_gpu_fallback(self):
        from unittest.mock import Mock

        import film

        with (
            patch.object(film, "media"),
            patch.object(
                film, "encode", side_effect=[RuntimeError("GPU"), None]
            ) as enc,
            patch.object(film, "verify", return_value={}),
        ):
            result = film.finish(None, None, Mock(), None, None)
            self.assertEqual(result["encoder"], "libx264")
            self.assertEqual(enc.call_count, 2)

    def test_abort_no_fallback(self):
        from unittest.mock import Mock

        import film

        with (
            patch.object(film, "media"),
            patch.object(film, "encode", side_effect=KeyboardInterrupt) as enc,
        ):
            with self.assertRaises(KeyboardInterrupt):
                film.finish(None, None, Mock(), None, None)
            self.assertEqual(enc.call_count, 1)
