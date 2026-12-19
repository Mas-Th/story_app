import argparse, fcntl, os, json, re
from pathlib import Path
from paths import ROOT
from rolling import roll
from lookup import lookup
from arc_setup import prepare, extend
from character_rules import Guard
from continuity import Beat, Decision
from create_series import create
from dispatch import handoff
from world import Series
from planner import Plan
from writer import Chapter
from logic import Review, review
from memory import Memory, recall, sha
from prompts import planning, writing, compact
from quality import check
from editor import editing
from export_story import export, manuscript
from local_model import resolve
from checkpoint import write


def schema_files():
    for model in (Series, Plan, Chapter, Review, Beat, Decision, Guard):
        write(
            ROOT / "contracts" / (model.__name__.lower() + ".v1.json"),
            model.model_json_schema(),
        )


def project(path):
    from layout import series_path
    folder = series_path(path)
    match = re.fullmatch(r"(\d{2,})_[A-Za-z0-9_-]+", folder.name)
    if folder.parent != ROOT.parent / "NOI_DUNG" or not match or int(match[1]) < 11:
        raise ValueError("Bộ truyện phải ở thư mục 11_ trở lên trong NOI_DUNG")
    return folder


def process(folder, s, m, until, plan_only=False):
    plan = m.ask("plan", planning(s), Plan)
    write(folder / "outline.generated.json", plan.model_dump())
    override = folder / "outline.json"
    if override.exists():
        plan = Plan.model_validate_json(override.read_text())
    if plan_only:
        return
    history = []
    if until and any(int(k[:4]) > until for k in m.stats() if k.endswith("-final")):
        raise ValueError(
            "Đã có chương sau mốc --until. Chạy write không giới hạn để giữ toàn bộ truyện."
        )
    for i in range(1, min(s.chapters, until or s.chapters) + 1):
        k = f"{i:04}"
        dest = folder / "chapters" / k
        dest.mkdir(exist_ok=True, parents=True)
        mem = recall(history)
        active_plan = plan
        if i == 1 and s.chapters > 1 and (folder / "hide_ending").exists():
            active_plan = plan.model_copy(
                update={"turning_point": "Chưa tiết lộ", "ending": "Chưa tiết lộ"}
            )
        prompt = writing(s, active_plan, i, mem)
        direction = dest / "direction.txt"
        if direction.exists():
            hint = direction.read_text().strip()
            if len(hint) > 800:
                raise ValueError("Ghi chú chương tối đa 800 ký tự")
            prompt += "\nChỉ dẫn riêng, ưu tiên cho chương này: " + hint
        draft = m.ask(k + "-draft", prompt, Chapter, 19 + i)
        write(dest / "draft.json", draft.model_dump())
        critique = m.ask(
            k + "-review", review(plan, draft, mem, i == s.chapters), Review, 100 + i
        )
        write(dest / "review.json", critique.model_dump())
        errors = check(draft, s, history) + critique.issues
        c = draft
        manual = dest / "override.json"
        used_manual = manual.exists()
        if used_manual:
            c = Chapter.model_validate_json(manual.read_bytes())
        elif errors:
            c = m.ask(k + "-edit", editing(prompt, draft, errors), Chapter, 200 + i)
            write(dest / "edit.json", c.model_dump())
        remaining = check(c, s, history)
        if remaining:
            raise ValueError(f"{k} cần override.json: " + ", ".join(remaining))
        key = sha(compact([prompt, c.model_dump()]))
        old = m.read(k + "-final", key, Chapter)
        if not old:
            m.save(
                k + "-final",
                key,
                c,
                dict(words=len(c.prose.split()), manual=used_manual),
            )
        write(dest / "final.json", c.model_dump())
        history.append(c)
        export(folder, s, i, c)
        if not (folder / "story.md").exists() or i == min(
            s.chapters, until or s.chapters
        ):
            manuscript(folder, s, history)
        m.mark(k, "exported", str(len(c.prose.split())) + " từ")


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "action",
        choices=[
            "init",
            "plan",
            "write",
            "status",
            "memory",
            "prepare",
            "extend",
            "schema",
            "check",
            "enqueue",
            "approve",
        ],
    )
    parser.add_argument("folder", nargs="?")
    parser.add_argument("--until", type=int)
    parser.add_argument("--query")
    parser.add_argument("--auto-editor", action="store_true")
    parser.add_argument("--use-empty", action="store_true")
    parser.add_argument("--title")
    parser.add_argument("--idea")
    parser.add_argument(
        "--style", default="Tiếng Việt, văn phong tự nhiên, hành động cụ thể."
    )
    parser.add_argument("--chapters", type=int, default=2)
    parser.add_argument("--words", type=int, default=180)
    parser.add_argument("--model", default="qwen3:8b")
    a = parser.parse_args()
    if a.action == "schema":
        return schema_files()
    if not a.folder or (a.until is not None and a.until < 1):
        parser.error("Cần thư mục bộ truyện và số chương hợp lệ")
    if a.action == "init":
        return create(a.folder, a.title, a.idea, a.style, a.chapters, a.words, a.model, use_empty=a.use_empty)
    folder = project(a.folder)
    s = Series.model_validate_json((folder / "series.json").read_bytes())
    m = Memory(folder)
    if a.action == "memory":
        if not m.db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='ledger'"
        ).fetchone():
            raise ValueError("Bộ chưa có sổ cuốn chiếu")
        print(json.dumps(lookup(m, a.until, a.query), ensure_ascii=False, indent=2))
        return
    if a.action == "status":
        print(
            json.dumps(
                dict(
                    state=m.db.execute(
                        "SELECT stage,status,detail,updated FROM state"
                    ).fetchone(),
                    steps=m.stats(),
                ),
                ensure_ascii=False,
                indent=2,
            )
        )
        return
    with (ROOT / "database/.model.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        if a.action == "prepare":
            return prepare(folder, s, m)
        if a.action == "extend":
            return extend(folder, s, m)
        if a.action in ("check", "enqueue", "approve"):
            if (folder / "arc.json").exists() or m.db.execute(
                "SELECT 1 FROM receipt WHERE stage LIKE '%-rolling'"
            ).fetchone():
                if any((folder / "chapters").glob("*/proposed.json")):
                    raise ValueError("Dùng editor.json để giữ đúng mạch")
                roll(
                    folder,
                    s,
                    m,
                    None
                    if a.action != "check" or (folder / "approved").exists()
                    else a.until,
                    True,
                )
            return handoff(folder, s, m, a.until, a.action)
        try:
            m.model = s.model
            m.model_id = resolve(s.model)
            if not m.model_id:
                raise ValueError("Chưa có model " + s.model)
            if a.action == "write" and (folder / "arc.json").exists():
                if roll(folder, s, m, a.until, auto=a.auto_editor) != "done":
                    return
            else:
                if (
                    a.action == "write"
                    and m.db.execute(
                        "SELECT 1 FROM receipt WHERE stage LIKE '%-rolling'"
                    ).fetchone()
                ):
                    raise ValueError("Thiếu arc.json, không đổi chế độ giữa bộ")
                process(folder, s, m, a.until, a.action == "plan")
            m.mark(a.action, "done")
        except (Exception, KeyboardInterrupt) as e:
            m.mark(a.action, "paused", str(e) or "Đã ngắt")
            raise
        finally:
            write(folder / "metrics.json", m.stats())


if __name__ == "__main__":
    main()
