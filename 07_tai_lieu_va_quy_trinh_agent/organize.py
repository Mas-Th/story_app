"""Human-readable local media views. Never relocate pipeline inputs or outputs."""
import json
import layout
import os
import re
from collections import defaultdict
from pathlib import Path
from tempfile import NamedTemporaryFile

from media_page import page


def read(path):
    return json.loads(path.read_text()) if path.is_file() else {}


def write(path, text):
    if path.is_symlink():
        raise ValueError(path)
    if path.exists() and path.read_text() == text:
        return
    with NamedTemporaryFile('w', dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def kind(path):
    suffix = path.suffix.lower()
    if suffix in {'.wav', '.mp3', '.flac', '.m4a'}:
        if path.name == 'mix.wav' or path.stem.startswith('film-'):
            return '04_am_thanh_da_tron'
        return '04_nhac' if path.stem.startswith('studio-') else '03_giong_doc'
    if suffix in {'.png', '.jpg', '.jpeg', '.webp'}:
        return '02_anh_dung'
    if suffix in {'.mp4', '.srt', '.vtt'}:
        return '05_video_phu_de'
    return '06_ky_thuat'


class View:
    def __init__(self, root):
        self.root = root
        self.base = root / '00_TRA_CUU'
        self.links = {}
        self.rows = []

    def add(self, dest, src, note=''):
        dest = Path(dest)
        if not src.exists():
            return
        if dest.is_absolute() or '..' in dest.parts or not src.resolve().is_relative_to(self.root):
            raise ValueError(dest)
        target = str(src.relative_to(self.root))
        if str(dest) in self.links:
            if self.links[str(dest)] != target:
                raise ValueError(dest)
            return
        self.links[str(dest)] = target
        self.rows.append((str(dest), target, note))

    def save(self):
        base = self.base
        manifest = base / '.links.json'
        if base.is_symlink() or (base.exists() and not manifest.is_file() and any(base.iterdir())):
            raise FileExistsError(base)
        base.mkdir(exist_ok=True)
        old = read(manifest)
        for section in ('01_theo_bo', '02_dung_chung', '03_he_thong', '04_chua_phan_loai', '99_thu_nghiem'):
            if (base / section).is_symlink():
                raise ValueError(section)
            (base / section).mkdir(exist_ok=True)
        # Only refresh our own unchanged shortcuts, never follow a substituted directory.
        for name in sorted(old.keys() | self.links.keys()):
            dest = base / name
            if not dest.is_relative_to(base) or '..' in dest.parts or dest.parent.resolve() != dest.parent:
                raise ValueError(dest)
            if dest.is_symlink():
                actual = os.readlink(dest)
                if name in self.links and actual == os.path.relpath(self.root / self.links[name], dest.parent):
                    continue
                if name not in old or actual != os.path.relpath(self.root / old[name], dest.parent):
                    raise FileExistsError(dest)
                dest.unlink()
            if name in self.links:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.symlink_to(os.path.relpath(self.root / self.links[name], dest.parent))
        write(manifest, json.dumps(self.links, ensure_ascii=False, sort_keys=True))
        write(base / '00_TIM_KIEM.html', page(sorted(self.rows)))


def build(root, entries, groups):
    view = View(root)
    add = view.add
    data = root / 'DATA'
    front = root / '02_frontend_remotion'
    art = root / '04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh'
    shared = Path('02_dung_chung')
    system = Path('03_he_thong')
    unknown = Path('04_chua_phan_loai')
    known = set()
    images = defaultdict(set)
    owners = defaultdict(set)
    live = {item['id'] for group in groups for item in group['items']}

    def job(folder, source, owner):
        if not source.is_file():
            return
        obj = read(source)
        key = obj['id']
        if not re.fullmatch('[a-zA-Z0-9_-]{1,48}', key):
            raise ValueError(key)
        known.add(key)
        out = layout.output(key, root)
        add(folder / '00_job.json', source, key)
        for name in ['final.mp4', 'versions', 'current.json', 'timeline.json', 'logs', 'state.json']:
            category = '05_video_phu_de' if name in ('final.mp4', 'versions', 'current.json') else '06_ky_thuat'
            add(folder / category / name, out / name)
        for file in out.glob('*'):
            if file.is_file() and kind(file) != '06_ky_thuat' and file.name != 'final.mp4':
                add(folder / kind(file) / file.name, file)
        add(folder / '06_ky_thuat/mo_ta_anh.json', layout.brief(key, root))
        scenes = {s['id']: s for s in obj['scenes']}
        for s in scenes.values():
            layers = (s.get('direction') or {}).get('layers', [])
            for name in [s.get('image'), *(layer.get('image') for layer in layers)]:
                if name and re.fullmatch(r'[a-zA-Z0-9_-]+\.(png|jpg|jpeg|webp)', name):
                    images[name].add(owner)
                    add(folder / '01_anh_goc' / name, layout.original(name, art / 'inbox'))
        for f in sorted(layout.assets(key, root).rglob('*')):
            if not f.is_file() or f.name.startswith('.'):
                continue
            scene = scenes.get(f.stem, {})
            note = ' '.join(filter(None, [scene.get('title'), scene.get('voice_id'), scene.get('text')]))
            add(folder / kind(f) / f.name, f, note)
            owners[f.stat().st_ino, f.stat().st_dev].add(owner)

    for name in entries:
        src = root / 'NOI_DUNG' / name
        number = name.split('_')[0]
        base = Path('01_theo_bo') / name
        for filename in ('README.md', 'story.md', 'dan_y.md', 'arc.json', 'outline.json',
                         'matrix.csv', 'voices.json', 'series.json', 'approved/story.md'):
            add(base / '00_bien_tap' / filename, src / filename)
        size = read(src / 'episodes.json').get('chaptersPerEpisode')
        def chapter(n):
            parent = base / f'tap_{(n-1)//size+1:02}' if type(size) is int and size > 0 else base
            return parent / f'chuong_{n:02}'

        for lesson in layout.lessons(src):
            job(base / lesson.parent.relative_to(src), lesson, name)
            add(base / lesson.parent.relative_to(src) / 'bai_hoc.md', lesson.with_name('bai_hoc.md'))
        job(base / 'phim', src / 'job.json', name)
        for ep in sorted(src.glob('tap_*')):
            if not re.fullmatch('tap_[0-9]+', ep.name) or not ep.is_dir():
                continue
            folder = base / ep.name
            job(folder / 'ban_dung', ep / 'job.json', name)
            for file in ep.iterdir():
                if file.name == 'boards':
                    add(folder / 'tranh_mau', file)
                elif file.is_file() and file.name != 'job.json' and not file.name.startswith('.'):
                    add(folder / ('tai_lieu' if kind(file) == '06_ky_thuat' else kind(file)) / file.name, file)
        for ch in (src / 'chapters').glob('[0-9]*'):
            if ch.name.isdigit() and ch.is_dir():
                add(chapter(int(ch.name)) / '00_ban_thao', ch)
        signatures = defaultdict(set)
        def signature(file):
            return tuple((s['id'], s['text']) for s in read(file)['scenes'])

        for prefix, label in [('jobs', '01_dang_viet'), ('approved/jobs', '02_da_duyet')]:
            for file in (src / prefix).glob('*.json'):
                suffix = file.stem.rsplit('-', 1)[-1]
                if suffix.isdigit():
                    signatures[signature(file)].add(int(suffix))
                    dst = chapter(int(suffix)) / label
                    if prefix == 'jobs' and (src / 'approved/jobs' / file.name).is_file():
                        add(dst / '00_job.json', file)
                    else:
                        job(dst, file, name)
        preview = data / '01_bo' / name / '10_preview_ai'
        for item in read(preview / 'manifest.json').get('items', []):
            n = int(item['chapter'])
            if f'Bo-{number}-AI-{n:02}' in live and re.fullmatch('auto-[0-9a-f]{24}', item['job']):
                job(chapter(n) / '03_xem_thu', preview / f'chuong_{n:02}' / (item['job'] + '.json'), name)

        # Older previews stay separate. Require both the series directory and a unique
        # match of all scene IDs and lines, never a title or job-name substring.
        for file in sorted(preview.glob('chuong_*/auto-*.json')):
            if file.stem in known or not re.fullmatch('auto-[0-9a-f]{24}', file.stem):
                continue
            try:
                matches = signatures.get(signature(file), set())
                if read(file)['id'] != file.stem:
                    continue
            except (KeyError, ValueError, TypeError):
                continue
            if len(matches) == 1:
                job(chapter(next(iter(matches))) / '90_xem_thu_cu' / file.stem, file, name)

    for file in (front / 'output').rglob('job.json'):
        folder = file.parent
        if folder.name.startswith('.') or folder.name in known or not folder.is_dir():
            continue
        trial = data / '99_thu_nghiem' / folder.name / 'output'
        if trial.exists() and folder.samefile(trial):
            add(Path('99_thu_nghiem') / folder.name, trial.parent)
        else:
            add(unknown / 'ket_qua' / folder.name, folder)
            add(unknown / 'tai_nguyen' / folder.name, layout.assets(folder.name, root))
    test_images = set()
    for trial in (data / '99_thu_nghiem').glob('*'):
        if trial.is_dir() and not trial.name.startswith('.'):
            add(Path('99_thu_nghiem') / trial.name, trial)
            if (trial / 'output/job.json').is_file():
                for scene in read(trial / 'output/job.json').get('scenes', []):
                    image = scene.get('image')
                    if image and Path(image).name == image and (layout.original(image, art / 'inbox')).is_file():
                        test_images.add(image)
                        add(Path('99_thu_nghiem/00_anh_goc') / trial.name / image, layout.original(image, art / 'inbox'))
    for f in (art / 'inbox').rglob('*'):
        if not f.is_file() or f.name.startswith('.'):
            continue
        if not images[f.name] and f.name not in test_images:
            add(unknown / 'anh_inbox' / f.name, f)
        elif len(images[f.name]) > 1:
            add(shared / 'anh_nhieu_bo' / f.name, f, ' '.join(sorted(images[f.name])))
    for f in (front / 'public/shared').rglob('*'):
        if not f.is_file() or f.name.startswith('.'):
            continue
        users = owners[f.stat().st_ino, f.stat().st_dev]
        if len(users) > 1:
            add(shared / 'nhieu_bo' / kind(f) / f.name, f, ' '.join(sorted(users)))
        elif not users:
            add(unknown / 'kho_dem' / kind(f) / f.name, f)
    for part in ['tranh', 'nhac', 'presets.json', 'README.md']:
        path = data / '02_shared_assets' / part
        add(shared / part, path)
        if path.is_dir():
            for file in path.iterdir():
                if file.is_file() and not file.name.startswith('.'):
                    view.rows.append((str(shared / part / file.name), str(file.relative_to(root)), ''))
    for part in ['01_backend_tts/app', '01_backend_tts/outputs', '02_frontend_remotion/src', '02_frontend_remotion/films',
                 '03_n8n/workflows', '04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/briefs',
                 '06_thu_vien_chuyen_dong/presets.json', '07_tai_lieu_va_quy_trinh_agent/examples',
                 '08_ollama_story_engine/docs', 'logs', 'PROJECT_MAP.md']:
        add(system / part, root / part)
    for folder in (root / '08_ollama_story_engine').glob('[0-9][0-9]_*'):
        if folder.is_dir():
            add(system / folder.parent.name / folder.name, folder)
    for module in [*root.glob('[0-9][0-9]_*'), *(root / 'CONG_CU').glob('[0-9][0-9]_*')]:
        if module.is_dir() and module != view.base:
            for f in module.iterdir():
                if f.name == 'README.md' or f.suffix in {'.py', '.sh'}:
                    add(system / module.name / f.name, f)
    view.save()
    for module in [data, front, art, root / '01_backend_tts', root / '08_ollama_story_engine']:
        shortcut = module / '00_TRA_CUU'
        if module.is_dir() and not module.is_symlink() and not shortcut.is_symlink() and not shortcut.exists():
            shortcut.symlink_to('../00_TRA_CUU')
    for name in entries:
        shortcut = data / '01_bo' / name / '00_TRA_CUU'
        dest = view.base / '01_theo_bo' / name
        if dest.is_dir() and shortcut.parent.is_dir() and not shortcut.is_symlink() and not shortcut.exists():
            shortcut.symlink_to(os.path.relpath(dest, shortcut.parent))
    print(f'Tra cứu {len(view.links)} mục tại 00_TRA_CUU')
