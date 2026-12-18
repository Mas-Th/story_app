"""One verified handoff per chapter. Never advance from an unreviewed draft."""

from checkpoint import write
from character_rules import load_rules, violations
from continuity import Ledger, Decision, load_arc, audit
from export_story import export, manuscript, make_job
from memory import sha
from matrix_view import matrix_csv
from planner import Plan
from prompts import compact
from quality import check
from rolling_prompt import rolling_prompt
from writer import Chapter


def roll(folder, s, m, until=None, verify=False, auto=False):
    if (folder / "voices.json").exists():
        auto = False  # Dialogue roles need the reviewed text.
    plan = Plan.model_validate_json((folder / "outline.json").read_bytes())
    beats = load_arc(folder, s)
    ledger = Ledger(m)
    history = []
    guards = load_rules(folder)
    last = m.db.execute("SELECT coalesce(max(n),0) FROM ledger").fetchone()[0]
    if last > len(beats):
        raise ValueError("Thiếu nhịp đã duyệt")
    stop = min(until or s.chapters, s.chapters)
    if not verify and stop < last:
        raise ValueError("Không rút ngắn bộ đã chốt")
    for n, b in enumerate(beats[:stop], 1):
        k = f"{n:04}"
        dest = folder / "chapters" / k
        packet = ledger.packet(n, b)
        prompt = rolling_prompt(s, plan, n, b.beat, packet)
        stage = k + "-rolling"
        if verify:
            row = m.db.execute(
                "SELECT request FROM receipt WHERE stage=?", (stage,)
            ).fetchone()
            if not row:
                raise ValueError("Chưa viết chương " + k)
            draft = m.read(stage, row[0], Chapter)
        else:
            dest.mkdir(exist_ok=True, parents=True)
            draft = m.ask(stage, prompt, Chapter, 19 + n)
            write(dest / "draft.json", draft.model_dump())
        ticket = sha(
            compact(
                [
                    s.model_dump(),
                    ledger.head,
                    b.model_dump(),
                    prompt,
                    draft.model_dump(),
                ]
            )
        )
        task = dict(
            request=ticket,
            chapter=n,
            previous=ledger.head,
            context=packet,
            contract=b.model_dump(),
            draft_sha=sha(draft.model_dump_json()),
            analysis=audit(draft, b),
            issues=check(draft, s, history),
        )
        task["character_flags"] = violations(draft, ledger.facts, guards)
        if not verify:
            write(dest / "handoff.json", task)
        editor = dest / "editor.json"
        machine = dest / "auto-editor.json"
        if not editor.exists() and not verify and auto and n > last and not machine.exists():
            from auto_editor import propose
            propose(dest, m, task, draft, s, history, b, ledger.facts, guards)
        if not editor.exists() and (n <= last or auto) and machine.exists():
            editor = machine
        if not editor.exists():
            if verify or n <= last:
                raise ValueError("Thiếu quyết định biên tập " + k)
            m.mark(k, "awaiting_editor", str(editor))
            return "awaiting_editor"
        decision = Decision.model_validate_json(editor.read_bytes())
        if ticket != decision.request:
            raise ValueError("Biên tập không khớp đầu vào chương " + k)
        c = decision.chapter
        report = audit(c, b)
        problems = check(c, s, history) + report["missing"] + report["forbidden"]
        problems += violations(c, ledger.facts, guards)
        if problems:
            raise ValueError(f"{k}: cần biên tập lại {problems}")
        if verify and n > last:
            raise ValueError("Chưa ghi sổ chương " + k)
        if (folder / "voices.json").exists():
            make_job(folder, s, n, c)  # Check casting before committing the chapter.
        ledger.commit(n, b, ticket, decision)
        history.append(c)
        if not verify:
            write(dest / "final.json", c.model_dump())
            write(
                dest / "analysis.json",
                dict(
                    before=task["analysis"],
                    flags=task["character_flags"],
                    after=report,
                    notes=decision.notes,
                    head=ledger.head,
                ),
            )
            export(folder, s, n, c)
            if n > last or n == stop:
                manuscript(folder, s, history)
                matrix_csv(folder, ledger.matrix)
                write(
                    folder / "matrix.json",
                    dict(
                        head=ledger.head,
                        states=ledger.facts,
                        threads=ledger.threads,
                        events=ledger.matrix,
                    ),
                )
            m.mark(k, "exported", ledger.head)
    if len(beats) < stop:
        if verify:
            raise ValueError("Cần bổ sung nhịp tiếp theo")
        m.mark(str(len(beats) + 1), "awaiting_arc")
        return "awaiting_arc"
    return "done"
