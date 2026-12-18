"""Opt-in Qwen pass. Only valid candidates enter the rolling ledger."""
from character_rules import violations
from checkpoint import write
from continuity import Decision, audit
from prompts import compact
from quality import check
from writer import Chapter


def propose(dest, m, task, draft, series, history, beat, facts, guards):
    number = task["chapter"]
    candidate = draft
    errors = task["issues"] + task["character_flags"]
    errors += task["analysis"]["missing"] + task["analysis"]["forbidden"]
    for attempt in (1, 2):
        source = dict(beat=beat.beat, need=beat.need, avoid=beat.avoid,
                      facts=facts, errors=errors, chapter=candidate.model_dump())
        prompt = (
            f"Biên tập chương {number}/{series.chapters}, khoảng {series.words} từ. "
            "Sửa mâu thuẫn và lỗi xưng hô. Giữ đúng điểm dừng. "
            "Viết nguyên văn từng cụm need trong lời kể, tuyệt đối tránh các cụm avoid. "
            "Mỗi cảnh có hình minh họa phù hợp. Tóm tắt đúng lời kể. "
            + compact(source)
        )
        candidate = m.ask(f"{number:04}-auto-{attempt}", prompt, Chapter, 7000 + 2*number + attempt)
        report = audit(candidate, beat)
        errors = check(candidate, series, history) + violations(candidate, facts, guards)
        errors += report["missing"] + report["forbidden"]
        write(dest / f"candidate-{attempt}.json", dict(request=task["request"],
              chapter=candidate.model_dump(), errors=errors, model=m.model))
        if not errors:
            decision = Decision(request=task["request"], chapter=candidate,
                                notes=f"Ollama {m.model} · tự biên tập lượt {attempt}")
            write(dest / "auto-editor.json", decision.model_dump())
            return True
    return False
