import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from checkpoint import Checkpoint
from releases import Releases


class Versions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.store = Releases(self.folder)
        self.state = Checkpoint(self.folder)

    @staticmethod
    def builder(content):
        def build(path):
            path.write_bytes(content)
            return {}

        return build

    def publish(self, key):
        return self.store.publish(key, self.state, self.builder(key.encode()))

    def test_reuse_and_restore(self):
        a = self.publish("first")
        b = self.publish("second")
        self.assertEqual(b["version"], "v002")
        self.store.activate(a, self.state)
        self.assertEqual(self.store.final.read_bytes(), b"first")
        self.store.publish(
            "second", self.state, lambda _: self.fail("duplicate render")
        )
        self.assertEqual(self.store.ids(), [2, 1])
        self.assertEqual(self.store.final.read_bytes(), b"second")
        self.assertEqual(
            json.loads((self.folder / "current.json").read_text())["version"], "v002"
        )

    def test_repair_final(self):
        a = self.publish("a")
        self.store.final.write_bytes(b"broken")
        self.assertEqual(self.store.file(a).read_bytes(), b"a")
        self.store.publish("a", self.state, lambda _: self.fail("duplicate render"))
        self.assertEqual(self.store.final.read_bytes(), b"a")

    def test_cancel_or_failed_verification(self):
        self.publish("a")
        for exc in (KeyboardInterrupt, ValueError):

            def build(path, exc=exc):
                path.write_bytes(b"partial")
                raise exc()

            with self.assertRaises(exc):
                self.store.publish("b", self.state, build)
            self.assertEqual(self.store.final.read_bytes(), b"a")
            self.assertEqual(self.store.ids(), [1])

    def test_broken_archive_rejected(self):
        first = self.publish("a")
        self.publish("b")
        self.store.file(first).write_bytes(b"bad")
        with self.assertRaises(ValueError):
            self.store.activate(first, self.state)
        self.assertEqual(self.store.final.read_bytes(), b"b")
        self.assertIsNone(self.store.find("a"))

    def test_orphan_number_never_overwritten(self):
        orphan = self.store.archive / "v001.mp4"
        orphan.write_bytes(b"orphan")
        self.assertEqual(self.publish("first")["version"], "v002")
        self.assertEqual(orphan.read_bytes(), b"orphan")

    def test_no_old_partial_reused(self):
        path = self.folder / "picture.mp4"
        path.write_bytes(b"old")
        with self.assertRaises(FileNotFoundError):
            self.state.produce("picture", ["x"], path, lambda _: None)
        self.assertEqual(path.read_bytes(), b"old")
