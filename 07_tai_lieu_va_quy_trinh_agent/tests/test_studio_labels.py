import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio_catalog import graphic_labels


class StudioLabels(unittest.TestCase):
    def test_optional_and_series_local(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "graphic-labels.json"
            self.assertEqual(graphic_labels(path.parent), {})
            labels = {"token": ["Thẻ số 1", "Bến sông"]}
            path.write_text(json.dumps(labels))
            self.assertEqual(graphic_labels(path.parent), labels)
            self.assertEqual(graphic_labels(path.parent / "other"), {})

    def test_bad_labels(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "graphic-labels.json"
            for value in ([], {"map": "abc"}, {"unknown": ["a"]},
                          {"token": [1]}, {"token": ["a", "b", "c"]}):
                path.write_text(json.dumps(value))
                with self.assertRaises(ValueError):
                    graphic_labels(path.parent)
