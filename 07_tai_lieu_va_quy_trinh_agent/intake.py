"""Local script intake. Preserve prose and split only at word boundaries."""

import textwrap
import layout
from pathlib import Path

from contracts_v1 import Job

INBOX = (
    Path(__file__).resolve().parents[1]
    / "04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/inbox"
)


def read_job(path):
    if path.suffix.lower() == ".json":
        return Job.model_validate_json(path.read_bytes())
    if path.suffix.lower() != ".txt":
        raise ValueError(f"Chỉ nhận .txt hoặc .json: {path}")
    scenes = []
    title = path.stem.replace("-", " ")[:42]
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("# "):
            title = line[2:].strip()
            continue
        for part in textwrap.wrap(
            line, width=380, break_long_words=False, break_on_hyphens=False
        ):
            sid = f"{len(scenes) + 1:03}"
            names = [
                f"{path.stem}-{sid}.{ext}" for ext in ("jpg", "png", "jpeg", "webp")
            ]
            found = [name for name in names if layout.original(name, INBOX).is_file()]
            if len(found) > 1:
                raise ValueError(f"Nhiều ảnh cùng cảnh {sid}")
            scenes.append(
                dict(id=sid, title=title, text=part, image=found[0] if found else None)
            )
    return Job(version=1, id=path.stem, scenes=scenes)
