
from pathlib import Path

"""Validate generated jobs without sending any untrusted prose to a shell."""

import json, subprocess
from paths import ROOT
from writer import Chapter
from contracts_v1 import Job
from export_story import make_job
from intake import read_job


def validate_jobs(folder, s, m, until=None):
    paths = []
    for i in range(1, min(s.chapters, until or s.chapters) + 1):
        stage = f"{i:04}-final"
        row = m.db.execute(
            "SELECT request FROM receipt WHERE stage=?", (stage,)
        ).fetchone()
        if not row:
            raise ValueError(f"Chưa có biên nhận {stage}")
        c = m.read(stage, row[0], Chapter)
        source = folder / "chapters" / f"{i:04}" / "final.json"
        if Chapter.model_validate_json(source.read_bytes()) != c:
            raise ValueError(f"Bản chốt đã bị thay đổi: {source}")
        expected = make_job(folder, s, i, c)
        path = folder / "jobs" / (expected.id + ".json")
        if read_job(path) != expected:
            raise ValueError(f"Job khác bản chốt: {path}")
        paths.append(path)
    return paths


def approved(folder, s, paths, create):
    from tempfile import TemporaryDirectory
    from export_story import export, manuscript
    from quality import check
    from checkpoint import digest

    archive = folder / "approved"
    with TemporaryDirectory(dir=folder) as temp:
        dest = Path(temp) / "approved"
        dest.mkdir()
        if (folder / "voices.json").exists():
            (dest / "voices.json").write_bytes((folder / "voices.json").read_bytes())
        chapters = []
        for i, _ in enumerate(paths, 1):
            source = folder / "chapters" / f"{i:04}"
            proposal = source / "proposed.json"
            c = Chapter.model_validate_json(
                (proposal if proposal.exists() else source / "final.json").read_bytes()
            )
            issues = check(c, s, chapters)
            if issues:
                raise ValueError(f"Chương {i}: " + ", ".join(issues))
            chapters.append(c)
            export(dest, s, i, c)
        manuscript(dest, s, chapters)
        if create and not archive.exists():
            dest.rename(archive)
        else:
            for path in dest.rglob("*"):
                if path.is_file() and digest(path) != digest(
                    archive / path.relative_to(dest)
                ):
                    raise ValueError(
                        "Bản duyệt không khớp. Giữ nguyên bản đã duyệt, tạo bộ mới khi muốn đổi nội dung."
                    )
    return [archive / "jobs" / p.name for p in paths]


def handoff(folder, s, m, until, action):
    paths = validate_jobs(folder, s, m, until)
    if action == "approve" and until and until < s.chapters:
        raise ValueError("Duyệt toàn bộ sau khi viết xong")
    use_approved = action == "approve" or (folder / "approved").exists()
    if use_approved:
        all_paths = validate_jobs(folder, s, m)
        paths = approved(folder, s, all_paths, action == "approve")[: len(paths)]
    if action == "enqueue":
        if not use_approved:
            raise ValueError("Đọc bản thảo và dùng approve trước khi gửi")
        subprocess.run(
            [str(ROOT.parent / "queue.sh"), "add", *map(str, paths)], check=True
        )
    print(
        json.dumps(
            dict(
                series=s.id,
                validated=len(paths),
                approved=use_approved,
                submitted=action == "enqueue",
            ),
            ensure_ascii=False,
        )
    )
