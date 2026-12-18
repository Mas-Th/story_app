"""Scaffold one chapter without exposing future beats to the draft model."""

from checkpoint import write
from continuity import Beat, load_arc
from planner import Plan
from lookup import lookup


def prepare(folder, s, m):
    dest = folder / "arc.json"
    plan = folder / "outline.json"
    if not plan.exists():
        generated = folder / "outline.generated.json"
        if not generated.exists():
            raise ValueError("Chạy plan hoặc chuẩn bị outline.json trước.")
        write(plan, Plan.model_validate_json(generated.read_bytes()).model_dump())
    arc = load_arc(folder, s) if dest.exists() else []
    if (
        not arc
        and m.db.execute("SELECT 1 FROM receipt WHERE stage LIKE '%-draft'").fetchone()
    ):
        raise ValueError("Không đổi quy trình cho bộ đã viết. Dùng mã mới.")
    boundary = (
        lookup(m)
        if m.db.execute("SELECT 1 FROM sqlite_master WHERE name='ledger'").fetchone()
        else dict(states={}, events=[], threads={}, head="root")
    )
    index = len(boundary["events"]) + 1
    if index > s.chapters:
        raise ValueError("Đã chốt toàn bộ chương")
    if len(arc) >= index:
        raise ValueError("Đã có nhịp cho chương tiếp theo. Chạy write.")
    form = folder / f"beat-{index:04}.json"
    if not form.exists():
        write(
            form,
            dict(
                previous=boundary["head"],
                states=boundary["states"],
                threads=boundary["threads"],
                next=Beat(beat="VIẾT NHỊP Ở ĐÂY").model_dump(),
            ),
        )
    print(form)


def extend(folder, s, m):
    import json
    from continuity import transition

    dest = folder / "arc.json"
    arc = load_arc(folder, s) if dest.exists() else []
    if m.db.execute("SELECT 1 FROM receipt WHERE stage LIKE '%-draft'").fetchone():
        raise ValueError("Bộ cũ đã có chương.")
    boundary = (
        lookup(m)
        if m.db.execute("SELECT 1 FROM sqlite_master WHERE name='ledger'").fetchone()
        else dict(states={}, events=[], threads={}, head="root")
    )
    index = len(arc) + 1
    if len(boundary["events"]) != len(arc) or index > s.chapters:
        raise ValueError("Kiểm tra lại số chương đã chốt")
    form = json.loads((folder / f"beat-{index:04}.json").read_text())
    if form.get("previous") != boundary["head"]:
        raise ValueError("Phiếu lập nhịp đã cũ")
    b = Beat.model_validate(form["next"])
    if b.beat == "VIẾT NHỊP Ở ĐÂY":
        raise ValueError("Cần viết nhiệm vụ chương")
    transition(boundary["states"], boundary["threads"], b, index, index == s.chapters)
    write(dest, [v.model_dump() for v in [*arc, b]])
    print("Đã nhận nhịp", index)
