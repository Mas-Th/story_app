import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from capacity import budget, split


class CapacityTests(unittest.TestCase):
    @patch("capacity.os.sched_getaffinity", return_value=set(range(16)))
    @patch.dict("os.environ", YT_RENDER_TABS="8", YT_TTS_SERVERS="4")
    def test_local(self, _):
        self.assertEqual(budget("render", 22), 8)
        self.assertEqual(budget("voice", 22), 4)
        self.assertEqual(budget("voice", 5), 1)
        self.assertEqual(budget("render", 5), 1)

    def test_disjoint(self):
        for count in (1, 2, 3, 4, 10):
            lanes = split(8, count)
            self.assertEqual(sorted(i for lane in lanes for i in lane), list(range(8)))
            self.assertLessEqual(max(map(len, lanes)) - min(map(len, lanes)), 1)

    def test_single(self):
        self.assertEqual(list(split(4, 1)[0]), [0, 1, 2, 3])

    def test_series_rotation(self):
        from batch import interleave
        from tempfile import TemporaryDirectory

        with TemporaryDirectory() as tmp:
            folders = [Path(tmp) / letter for letter in "abcd"]
            for folder in folders:
                folder.mkdir()
                (folder / (folder.name + "-01.txt")).touch()
            (folders[0] / "a-02.json").touch()
            self.assertEqual(
                [p.stem for p in interleave(folders)],
                ["a-01", "b-01", "c-01", "d-01", "a-02"],
            )
