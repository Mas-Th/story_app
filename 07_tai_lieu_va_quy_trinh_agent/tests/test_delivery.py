import sys
import json
import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock
from urllib.error import HTTPError
from io import BytesIO
from importlib.metadata import version

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import batch, delivery, speech


class Resilience(unittest.TestCase):
    def setUp(self):
        t = TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        p = patch.object(batch, "DATA", self.root / "db")
        p.start()
        self.addCleanup(p.stop)
        self.db = batch.open_db()
        self.addCleanup(self.db.close)
        self.job = self.root / "alpha.txt"
        self.job.write_text("Chào bạn.")
        with self.db:
            batch.enqueue(self.db, self.job)
        self.token = batch.begin(self.db)
        self.path = batch.DATA / self.token / "1.json"
        self.path.parent.mkdir()
        self.path.write_text(
            json.dumps(
                json.loads(self.db.execute("SELECT payload FROM jobs").fetchone()[0]),
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )

    def test_lost_reply_and_duplicate(self):
        delivery.confirm(self.path, "script", "ok")
        with patch("batch.subprocess.Popen", side_effect=AssertionError):
            for _ in range(2):
                self.assertEqual(
                    batch.advance(self.db, self.token, "script")["next"], "brief"
                )

    def test_corrupt_ack(self):
        delivery.confirm(self.path, "images", "ok")
        self.path.write_text("{}")
        self.assertIsNone(delivery.recover(self.path, "images"))
        delivery.receipt(self.path, "images").write_text("{")
        self.assertIsNone(delivery.recover(self.path, "images"))

    def test_damaged_package(self):
        with self.db:
            self.db.execute("UPDATE jobs SET payload='{}'")
        self.assertEqual(
            batch.advance(self.db, self.token, "script")["counts"], {"failed": 1}
        )

    def test_wait_resume(self):
        with self.db:
            self.db.execute("UPDATE jobs SET stage='voice'")
            self.db.execute("UPDATE runs SET stage='voice'")
        with patch.object(batch, "live_ports", return_value=[]):
            self.assertEqual(
                batch.advance(self.db, self.token, "voice")["counts"], {"waiting": 1}
            )
        delivery.resume_waiting(self.db, self.token, batch.STAGES)
        self.assertEqual(batch.report(self.db, self.token)["next"], "voice")

    def test_degraded(self):
        with patch.object(
            speech,
            "local_service",
            side_effect=[TimeoutError(), MagicMock(), RuntimeError()],
        ):
            self.assertEqual(speech.live_ports(MagicMock(), self.path, 3), [8001])

    @patch("speech.time.sleep")
    def test_overload(self, sleep):
        busy = HTTPError("local", 429, "busy", {"Retry-After": "3"}, BytesIO())
        with patch(
            "speech.urlopen",
            side_effect=[busy, TimeoutError(), ConnectionResetError(), TimeoutError()],
        ):
            with self.assertRaises(delivery.TemporaryFailure):
                speech._fetch(b'{"text":"abc","voice_id":null}', self.path, 8000)
        self.assertEqual(sleep.call_count, 3)
        self.assertEqual(sleep.call_args_list[0].args, (3,))

    @patch("speech.time.sleep")
    def test_bad_response(self, _):
        original = self.path.read_bytes()
        key = hashlib.sha256(
            json.dumps(["vieneu-v3-turbo", version("vieneu"), None, "abc"]).encode()
        ).hexdigest()
        with patch("speech.urlopen") as fetch:
            res = fetch.return_value.__enter__.return_value
            res.headers.get_content_type.return_value = "audio/wav"
            res.read.return_value = b"bad"
            for headers in [
                {"X-TTS-Audio-Id": "wrong"},
                {"X-TTS-Audio-Id": key, "X-TTS-SHA256": "wrong"},
                {"X-TTS-Audio-Id": key, "Content-Length": "100"},
            ]:
                res.headers.get.side_effect = headers.get
                with self.assertRaises(delivery.TemporaryFailure):
                    speech._fetch(b'{"text":"abc","voice_id":null}', self.path, 8000)
                self.assertEqual(original, self.path.read_bytes())

    def test_lost_start(self):
        self.assertEqual(batch.begin(self.db, True), self.token)

    def test_failed_spawn(self):
        import errno

        with patch("batch.subprocess.Popen", side_effect=OSError(errno.EAGAIN, "busy")):
            info = batch.advance(self.db, self.token, "script")
            self.assertEqual(info["counts"], {"waiting": 1})
