"""One physical location per job. Timeline v1 keeps logical asset/<id>/<file> URLs."""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / '02_frontend_remotion'
PUBLIC = FRONT / 'public'
OUT = FRONT / 'output'
SERIES = ROOT / 'NOI_DUNG'
ART = ROOT / '04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh'
TRIALS = ROOT / 'DATA/99_thu_nghiem'


def valid(key):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}', key):
        raise ValueError(key)
    return key


def chapter(src, n):
    config = src / 'episodes.json'
    size = json.loads(config.read_bytes())['chaptersPerEpisode'] if config.is_file() else None
    base = Path(src.name)
    if size:
        base /= f'tap_{(n-1)//size+1:02}'
    return base / f'chuong_{n:02}'


def lessons(src):
    for file in sorted(src.glob('lop_[0-9][0-9]/bai_[0-9][0-9]/job.json')):
        yield file


def new_route(key, root):
    sources = root / 'NOI_DUNG'
    for src in sorted(sources.glob('[0-9]*_*')):
        if not src.is_dir() or src.is_symlink():
            continue
        for file in lessons(src):
            if json.loads(file.read_bytes())['id'] == key:
                return file.parent.relative_to(sources) / key
        for file in [src / 'job.json', *src.glob('tap_[0-9]*/job.json')]:
            if file.is_file() and json.loads(file.read_bytes())['id'] == key:
                return Path(src.name) / ('phim' if file.parent == src else file.parent.name) / key
        preview = root / 'DATA/01_bo' / src.name / '10_preview_ai'
        for file in preview.glob('chuong_[0-9]*/' + key + '.json'):
            n = int(file.parent.name.split('_')[1])
            return chapter(src, n) / 'xem_thu' / key
        for prefix in ('approved/jobs', 'jobs'):
            if (src / prefix / (key + '.json')).is_file() and key.split('-')[-1].isdigit():
                return chapter(src, int(key.split('-')[-1])) / 'dung_chuong' / key
    return Path('00_job_le') / key


@lru_cache(maxsize=1024)
def route(key, root=ROOT):
    valid(key)
    out = root / '02_frontend_remotion/output'
    # Existing locations survive renames of source documents and edits to their text.
    found = [p.parent for p in out.glob('**/' + key + '/job.json')
             if not any(s.startswith('.') for s in p.relative_to(out).parts)]
    if len(found) > 1:
        raise ValueError(f'Trùng mã job {key}')
    if found:
        return found[0].relative_to(out)
    return new_route(key, root)


def output(key, root=ROOT):
    trial = root / 'DATA/99_thu_nghiem' / valid(key) / 'output'
    if (trial / 'job.json').is_file():
        return trial
    return root / '02_frontend_remotion/output' / route(key, root)


def assets(key, root=ROOT):
    base = root / '02_frontend_remotion/public/asset'
    if (base / '99_thu_nghiem' / valid(key)).is_symlink():
        return base / '99_thu_nghiem' / key
    return base / route(key, root)


def category(name):
    if name.endswith('.wav'):
        return 'nhac' if name.startswith('studio-') else 'ban_tron' if name.startswith('film-') else 'audio'
    return 'layers' if name.endswith('.png') else 'image'


def media(key, name):
    if not re.fullmatch(r'[A-Za-z0-9_-]+\.(wav|png|jpg)', name):
        raise ValueError(name)
    base = assets(key)
    if base.is_symlink() and not (base / category(name)).is_dir():
        return base / name
    return base / category(name) / name


def physical(url):
    match = re.fullmatch(r'asset/([A-Za-z0-9_-]+)/([^/]+)', url)
    if not match:
        raise ValueError(url)
    return media(*match.groups())


def render_props(props):
    # Only map typed fields. A caption can itself look like a relative path.
    for scene in props.get('scenes', []) + props.get('shots', []):
        for part in [scene, *((scene.get('direction') or {}).get('layers') or [])]:
            for field in ('audio', 'image'):
                if part.get(field):
                    part[field] = physical(part[field]).relative_to(PUBLIC).as_posix()
    return props


def original(name, inbox=ART / 'inbox'):
    if not re.fullmatch(r'[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)', name):
        raise ValueError(name)
    matches = [p for p in inbox.rglob(name) if p.is_file()]
    if len(matches) > 1:
        raise ValueError(f'Trùng tên ảnh gốc {name}')
    return matches[0] if matches else inbox / name


def brief(key, root=ROOT):
    return root / ART.name / 'briefs' / route(key, root).with_suffix('.json')


def input_path(value):
    path = Path(value)
    if not path.is_absolute() and path.parts and re.fullmatch(r'[1-9]\d+_[\w-]+', path.parts[0]):
        return SERIES / path
    return path


def series_path(value):
    return input_path(value).resolve(strict=True)
