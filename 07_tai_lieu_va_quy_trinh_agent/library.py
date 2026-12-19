"""Local file manager view. Never infer ownership from a substring of a job ID."""
import argparse
import fcntl
import json
import os
import sys
import re
import layout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FRONT = ROOT / "02_frontend_remotion"
ART = ROOT / "04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh"
DATA = ROOT / "DATA"
TRIALS = DATA / "99_thu_nghiem"


def link(path, source):
    if path.is_symlink() and path.resolve() == source.resolve():
        return
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"Không thay thế tệp có sẵn: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(os.path.relpath(source, path.parent))


def move(path, dest, compatible=True):
    if path.is_symlink() and path.resolve() == dest.resolve():
        return
    if not path.exists() and dest.exists():
        if compatible:
            link(path, dest)
        return
    if dest.exists() or dest.is_symlink() or path.is_symlink():
        raise FileExistsError(f"Kiểm tra lại {path} và {dest}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    path.rename(dest)
    if compatible:
        link(path, dest)


def archive(key):
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", key):
        raise ValueError(key)
    folder = layout.output(key)
    if json.loads((folder / "job.json").read_text())["id"] != key:
        raise ValueError(key)
    if json.loads((folder / "state.json").read_text())["status"] not in ("done", "prepared"):
        raise ValueError(f"Chưa hoàn tất {key}")
    target = TRIALS / key
    if folder == target / "output":
        return
    assets = layout.assets(key)
    move(folder, target / "output", False)
    move(assets, target / "asset", False)
    link(FRONT / "public/asset/99_thu_nghiem" / key, target / "asset")
    brief = layout.brief(key)
    if brief.exists():
        move(brief, target / "brief.json", False)
    link(target / "job.json", target / "output/job.json")


def current(key):
    # The selector is a link, never a second copy of the timeline.
    choices = list((DATA / "01_bo").glob(f"*/07_timeline/{key}.json"))
    if (TRIALS / key / "output").is_dir():
        target = TRIALS / key
    elif len(choices) == 1:
        target = choices[0].parents[1]
    else:
        target = layout.output(key)
    path = DATA / "00_dang_xem"
    if path.exists() and not path.is_symlink():
        raise FileExistsError(path)
    temp = path.with_name(f".active-{os.getpid()}")
    link(temp, target)
    temp.replace(path)


def select(number, chapter):
    matches = list((DATA / "01_bo").glob(number + "_*"))
    if len(matches) != 1:
        raise ValueError("Không xác định được bộ, chạy ./data.sh để cập nhật")
    folder = matches[0]
    if chapter is None:
        path = folder / "04_job.json"
    else:
        if not 1 <= chapter <= 9999:
            raise ValueError("Số chương phải từ 1 đến 9999")
        series = json.loads((folder / "01_nguon/series.json").read_text())
        key = f'{series["id"]}-{chapter:04}'
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", key):
            raise ValueError(key)
        path = folder / "04_job_da_duyet" / (key + ".json")
        if path.is_file() and json.loads(path.read_text())["id"] != key:
            raise ValueError("ID chương không khớp tên tệp")
    if not path.is_file():
        raise ValueError("Chưa có job phù hợp. Với truyện, thêm số chương đã duyệt.")
    return path


def index():
    entries = {}
    for src in sorted(layout.SERIES.glob("[1-9][0-9][0-9]*_*")):
        if not src.is_dir() or not re.fullmatch(r"\d{3,}_[a-zA-Z0-9_-]+", src.name):
            continue
        view = DATA / "01_bo" / src.name
        link(view / "01_nguon", src)
        for name, item in [("02_truyen.md", "approved/story.md"), ("03_chuong", "chapters"),
                           ("04_job_da_duyet", "approved/jobs"), ("04_job.json", "job.json")]:
            if (src / item).exists():
                link(view / name, src / item)
        jobs = [src / "job.json", *sorted((src / "approved/jobs").glob("*.json"))]
        entries[src.name] = []
        for job in jobs:
            if not job.is_file():
                continue
            obj = json.loads(job.read_text())
            key = obj["id"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]{1,48}", key):
                raise ValueError(key)
            entries[src.name].append(key)
            for scene in obj["scenes"]:
                names = [scene.get("image")] + [p["image"] for p in (scene.get("direction") or {}).get("layers", [])]
                for name in filter(None, names):
                    if not re.fullmatch(r"[a-zA-Z0-9_-]+\.(png|jpg|jpeg|webp)", name):
                        raise ValueError(name)
                    if (layout.original(name)).is_file():
                        link(view / "05_anh_goc" / name, layout.original(name))
            folder = layout.output(key)
            for label, path in [("06_anh_va_giong", layout.assets(key)),
                                ("07_timeline", folder / "timeline.json"),
                                ("08_ket_qua", folder),
                                ("09_mo_ta", layout.brief(key))]:
                if path.exists():
                    link(view / label / (key + path.suffix), path)
    return entries


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trial", nargs="+", default=[])
    parser.add_argument("--select", type=int)
    parser.add_argument("--chapter", type=int)
    args = parser.parse_args()
    if args.select is not None:
        try:
            print(select(str(args.select), args.chapter))
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        sys.exit(0)
    (FRONT / "output").mkdir(exist_ok=True)
    with (FRONT / "output/.pipeline.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for key in args.trial:
            archive(key)
        from studio_catalog import publish
        entries = index()
        publish(entries)
        print(json.dumps(entries, ensure_ascii=False, indent=2))
        active = FRONT / "src/remotion/01_VIDEO_CONFIG/active.ts"
        if active.is_file():
            match = re.search(r"^// Studio preview: ([a-zA-Z0-9_-]+)$", active.read_text(), re.M)
            if match:
                current(match[1])
