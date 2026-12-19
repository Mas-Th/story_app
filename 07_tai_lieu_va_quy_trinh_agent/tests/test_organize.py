import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from organize import View, build


class LocalBrowser(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.base = self.root / '00_TRA_CUU'

    def put(self, path, obj):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps(obj))
        return file

    def test_refresh_keeps_originals_and_local_files(self):
        src = self.put('file', {})
        view = View(self.root)
        view.add('link', src, '</script><script>bad()')
        view.save()
        view.save()
        self.assertNotIn('</script><script>bad()', (self.base / '00_TIM_KIEM.html').read_text())
        note = self.put('00_TRA_CUU/notes', {})
        View(self.root).save()
        self.assertFalse((self.base / 'link').is_symlink())
        self.assertTrue(src.exists() and note.exists())

    def test_no_replacement(self):
        src = self.put('file', {})
        View(self.root).save()
        self.put('00_TRA_CUU/mine', {})
        view = View(self.root)
        view.add('mine', src)
        with self.assertRaises(FileExistsError):
            view.save()
        with self.assertRaises(ValueError):
            view.add('../outside', src)

    def test_preview_and_episode(self):
        series = '111_test'
        key = 'auto-' + 'a' * 24
        preview = 'DATA/01_bo/111_test/10_preview_ai/'
        scene = dict(id='001', text='Lời', image='pic.png')
        self.put('NOI_DUNG/' + series + '/episodes.json', dict(chaptersPerEpisode=4))
        self.put('NOI_DUNG/' + series + '/jobs/story-0005.json', dict(id='story-0005', scenes=[scene]))
        self.put('NOI_DUNG/' + series + '/tap_02/job.json', dict(id='movie', scenes=[scene]))
        self.put(preview + 'manifest.json', dict(items=[dict(chapter=5, job=key)]))
        self.put(preview + 'chuong_05/' + key + '.json', dict(id=key, scenes=[scene]))
        self.put('02_frontend_remotion/public/asset/111_test/tap_02/chuong_05/xem_thu/' + key + '/audio/001.wav', {})
        self.put('04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/inbox/pic.png', {})
        build(self.root, {series: []}, [dict(items=[dict(id='Bo-111-AI-05')])])
        ep = self.base / '01_theo_bo/111_test/tap_02'
        self.assertTrue((ep / 'ban_dung/01_anh_goc/pic.png').is_file())
        self.assertTrue((ep / 'chuong_05/03_xem_thu/03_giong_doc/001.wav').is_file())
        build(self.root, {series: []}, [])
        self.assertTrue((ep / 'chuong_05/90_xem_thu_cu' / key / '00_job.json').is_file())
        self.assertFalse((ep / 'chuong_05/03_xem_thu/00_job.json').is_symlink())
