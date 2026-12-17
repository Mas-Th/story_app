import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import PRESETS, Checkpoint, Job, Motion, Timeline


class Recovery(unittest.TestCase):
    def test_reuse_and_corruption(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            out = root / "audio"
            calls = []

            def build(path):
                calls.append(1)
                path.write_bytes(b"ok")

            for _ in range(2):
                Checkpoint(root).produce("a", [1], out, build)
            self.assertEqual(len(calls), 1)
            out.write_bytes(b"broken")
            Checkpoint(root).produce("a", [1], out, build)
            Checkpoint(root).produce("a", [2], out, build)
            self.assertEqual(len(calls), 3)

    def test_input(self):
        base = {"id": "a", "title": "t", "text": "x"}
        for scenes in (
            [base, base],
            [dict(base, image="../bad.jpg")],
            [dict(base, image="x.png", three=True)],
            [dict(base, text=" ")],
        ):
            with self.assertRaises(ValueError):
                Job(version=1, id="x", scenes=scenes)
        for value in json.loads(PRESETS.read_text()).values():
            Motion.model_validate(value)
        with self.assertRaises(ValueError):
            Motion.model_validate({"from": 1, "to": 1, "pan": 5})

    def test_schema_sync(self):
        for model in (Job, Timeline):
            path = (
                Path(__file__).resolve().parents[1]
                / "contracts"
                / (model.__name__.lower() + ".v1.json")
            )
            self.assertEqual(model.model_json_schema(), json.loads(path.read_text()))
