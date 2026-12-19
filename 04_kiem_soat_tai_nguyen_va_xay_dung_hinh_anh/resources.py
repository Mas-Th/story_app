"""Resolve only local, declared images. Never guess or download missing assets."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INBOX = ROOT / "inbox"


def source(name):
    if not name:
        return None
    from layout import original
    path = original(name, INBOX).resolve(strict=True)
    if not path.is_relative_to(INBOX) or not path.is_file():
        raise ValueError(f"Outside inbox: {name}")
    if path.stat().st_size > 32 * 1024**2:
        raise ValueError(f"Image exceeds 32 MiB: {name}")
    return path


def plan(job, output):
    if shutil.disk_usage(output).free < 1024**3:
        raise OSError("Cần ít nhất 1 GiB trống.")
    for command in ("ffprobe", "node"):
        if not shutil.which(command):
            raise RuntimeError(f"Missing {command}")
    return [
        {
            "id": s.id,
            "brief": s.brief or s.title,
            **({"direction": s.direction.model_dump()} if s.direction else {}),
            "mode": s.direction.mode if s.direction else "three" if s.three else "image" if s.image else "landscape",
            "source": s.image,
            "target": "1280x720",
        }
        for s in job.scenes
    ]
