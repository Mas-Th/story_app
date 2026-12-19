import fcntl
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import handoff as h


class Handoff(unittest.TestCase):
    def test_partial_and_corrupt(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name, body in [('a','{"status":"cancelled"}'), ('b','{'), ('c','{"status":"prepared"}')]:
                (out/name).mkdir()
                (out/name/'state.json').write_text(body)
            counts, alerts = h.scan(out)
            self.assertEqual(sum(counts.values()), 3)
            self.assertEqual(alerts, [('a','cancelled'), ('b','unreadable')])
            self.assertEqual(h.queue(out), {})
            with (out/'.pipeline.lock').open('w') as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                self.assertTrue(h.busy(out))
            self.assertFalse(h.busy(out))

    def test_assets_and_wrong_id(self):
        job = h.Job(version=1,id='right',scenes=[
            dict(id='a',title='A',text='B',image='a.png',
                 direction=dict(mode='2d',layers=[dict(image='b.png',depth=.5)]))])
        with tempfile.TemporaryDirectory() as tmp, patch.object(h,'INBOX',Path(tmp)):
            self.assertEqual(h.assets(job), ['a.png','b.png'])
        with patch.object(h,'source',return_value=('input.json',job)), patch.object(h.subprocess,'run') as run:
            with self.assertRaises(ValueError):
                h.run('render',dict(job='input.json',id='wrong'))
            run.assert_not_called()
