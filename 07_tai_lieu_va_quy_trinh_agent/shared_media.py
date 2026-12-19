"""Content-addressed derived media. Sources and published versions are never linked."""
import fcntl
import json
import os
import re
import shutil
from contextlib import contextmanager
import layout
from pathlib import Path
from tempfile import TemporaryDirectory

from checkpoint import commit, digest, write

ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "DATA/02_shared_assets"
PUBLIC = ROOT / "02_frontend_remotion/public"
STORE = PUBLIC / "shared"
CACHE = LIB / ".cache"


def eligible(path, name):
    return (name.partition("/")[0] in {"image", "audio", "layer"}
            and path.is_relative_to(PUBLIC / "asset") and not path.parent.is_symlink())


@contextmanager
def guard(key):
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / (key[:2] + ".lock")).open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def reference(key, suffix):
    if not re.fullmatch("[a-f0-9]{64}", key) or suffix not in {".jpg", ".png", ".wav"}:
        raise ValueError("Mã tài nguyên không hợp lệ")
    return CACHE / (key + suffix + ".json")


def remember(key, obj):
    CACHE.mkdir(parents=True, exist_ok=True)
    write(reference(key, obj.suffix), {"sha256": obj.stem})


def lookup(key, suffix):
    ref = reference(key, suffix)
    if ref.exists():
        sha = json.loads(ref.read_bytes())["sha256"]
        if re.fullmatch("[a-f0-9]{64}", sha):
            obj = STORE / layout.category(sha + suffix) / (sha + suffix)
            if not obj.is_symlink() and obj.is_file() and digest(obj) == sha:
                return obj
    return None


def attach(obj, path):
    if path.is_symlink():
        raise ValueError(f"Không thay liên kết ngoài kho: {path}")
    if path.exists() and obj.samefile(path):
        return
    with TemporaryDirectory(dir=path.parent) as work:
        temp = Path(work) / path.name
        os.link(obj, temp)
        commit(temp, path)


def intern(path, sha):
    STORE.mkdir(exist_ok=True)
    obj = STORE / layout.category(sha + path.suffix) / (sha + path.suffix)
    obj.parent.mkdir(exist_ok=True)
    if obj.is_symlink() or path.is_symlink() or digest(path) != sha:
        raise ValueError(f"Sai SHA hoặc đường dẫn: {path}")
    if not obj.exists() or digest(obj) != sha:
        with TemporaryDirectory(dir=STORE) as work:
            temp = Path(work) / obj.name
            shutil.copyfile(path, temp)
            if digest(temp) != sha:
                raise ValueError("Tài nguyên đã thay đổi")
            temp.chmod(0o444)
            commit(temp, obj)
    attach(obj, path)
    return obj


def cached(key, path, build):
    with guard(key):
        obj = lookup(key, path.suffix)
        if obj:
            attach(obj, path)
        else:
            build(path)
            obj = intern(path, digest(path))
            remember(key, obj)


class Inventory:
    def __init__(self):
        self.files = {}
        self.paths = {}

    def add(self, job, relative, step=None, record=None, source=None):
        if relative in self.paths:
            return self.paths[relative]
        path = layout.media(job, Path(relative).name)
        if relative not in (f"asset/{job}/{path.name}", path.relative_to(PUBLIC).as_posix()) or path.parent.is_symlink():
            raise ValueError("Sai bộ tài nguyên")
        sha = record["sha256"] if record else digest(path)
        obj = intern(path, sha)
        if record:
            remember(record["key"], obj)
        url = obj.relative_to(PUBLIC).as_posix()
        item = self.files.setdefault(obj.name, dict(path=url, bytes=obj.stat().st_size, uses=[]))
        item["uses"].append(dict(job=job, step=step, source=source, alias=relative))
        self.paths[relative] = url
        return url

    def register(self, job, folder):
        steps = json.loads((folder / "state.json").read_bytes())["steps"]
        for scene in job.scenes:
            prefix = f"asset/{job.id}/{scene.id}"
            def add(kind, suffix, source=None, index=""):
                step = f"{kind}/{scene.id}" + ("/" + index if index else "")
                name = prefix + ("_" + index if index else "") + suffix
                self.add(job.id, name, step, steps[step], source)
            add("audio", ".wav")
            if scene.image:
                add("image", ".jpg", scene.image)
            if scene.direction:
                for i, layer in enumerate(scene.direction.layers):
                    add("layer", ".png", layer.image, str(i))

    def save(self):
        link = LIB / "media"
        if not link.is_symlink() and not link.exists():
            link.symlink_to(os.path.relpath(STORE, LIB))
        total = sum(len(v["uses"]) for v in self.files.values())
        saved = sum(v["bytes"] * (len(v["uses"])-1) for v in self.files.values())
        write(LIB / "index.json", dict(references=total, unique=len(self.files),
                                      saved_bytes=saved, files=self.files))
        print(f"Kho chung: {total} tham chiếu, {len(self.files)} tệp, giảm {saved:,} byte.")
