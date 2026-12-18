import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import fit_duration


class Duration(unittest.TestCase):
    def test_spread_remainder(self):
        shots = [SimpleNamespace(frames=f) for f in (10, 15)]
        fit_duration(shots, 1)
        self.assertEqual([s.frames for s in shots], [13, 17])

    def test_preserve_speech(self):
        shot = SimpleNamespace(frames=31)
        with self.assertRaises(ValueError):
            fit_duration([shot], 1)
        self.assertEqual(shot.frames, 31)
