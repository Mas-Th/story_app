import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import layout


class Layout(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.addCleanup(layout.route.cache_clear)
        self.root = Path(temp.name)
        self.series = self.root / 'NOI_DUNG/111_example'
        self.series.mkdir(parents=True)
        (self.series / 'episodes.json').write_text('{"chaptersPerEpisode":4}')

    def put(self, path, key):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({'id': key}))

    def test_sources(self):
        self.put(self.series / 'job.json', 'movie')
        self.put(self.series / 'tap_01/job.json', 'episode')
        self.put(self.series / 'jobs/story-0005.json', 'story-0005')
        self.put(self.root / 'DATA/01_bo/111_example/10_preview_ai/chuong_05/auto-abc.json', 'auto-abc')
        for key, parent in [('movie', 'phim'), ('episode', 'tap_01'),
                            ('story-0005', 'tap_02/chuong_05/dung_chuong'),
                            ('auto-abc', 'tap_02/chuong_05/xem_thu')]:
            route = Path('111_example') / parent / key
            self.assertEqual(layout.route(key, self.root), route)
            self.assertEqual(layout.assets(key, self.root), self.root / '02_frontend_remotion/public/asset' / route)
            self.assertEqual(layout.output(key, self.root), self.root / '02_frontend_remotion/output' / route)
        self.assertEqual(layout.route('other', self.root), Path('00_job_le/other'))

    def test_keep_existing_and_reject_duplicate(self):
        out = self.root / '02_frontend_remotion/output'
        self.put(out / 'original/job/job.json', 'job')
        self.assertEqual(layout.route('job', self.root), Path('original/job'))
        self.put(out / 'other/job/job.json', 'job')
        layout.route.cache_clear()
        with self.assertRaises(ValueError):
            layout.route('job', self.root)

    def test_resolve_only_media_fields(self):
        shot = dict(caption='asset/job/x.wav', audio='asset/job/x.wav', image='asset/job/x.jpg',
                    direction={'layers': [{'image': 'asset/job/x_0.png'}]})
        with patch.object(layout, 'assets', return_value=layout.PUBLIC / 'asset/title/job'):
            layout.render_props({'scenes': [shot]})
        self.assertEqual(shot['caption'], 'asset/job/x.wav')
        self.assertEqual(shot['audio'], 'asset/title/job/audio/x.wav')
        self.assertEqual(shot['image'], 'asset/title/job/image/x.jpg')
        self.assertEqual(shot['direction']['layers'][0]['image'], 'asset/title/job/layers/x_0.png')
        for url in ('asset/../x.wav', 'asset/id/../x.jpg', '/etc/passwd'):
            with self.assertRaises(ValueError):
                layout.physical(url)

    def test_unique_inbox(self):
        image = self.root / 'a/pic.png'
        self.put(image, 'first')
        self.assertEqual(layout.original('pic.png', self.root), image)
        self.put(self.root / 'b/pic.png', 'second')
        with self.assertRaises(ValueError):
            layout.original('pic.png', self.root)
