from pydantic import Field, TypeAdapter
from world import Record
import re, unicodedata


class Guard(Record):
    when: dict[str, str]
    actor: str = Field(max_length=48)
    forbid: list[str] = Field(min_length=1, max_length=30)
    reason: str = Field(max_length=200)


def load_rules(folder):
    source = folder / "rules.json"
    return (
        TypeAdapter(list[Guard]).validate_json(source.read_bytes())
        if source.exists()
        else []
    )


def violations(c, state, rules):
    def key(s):
        return " ".join(unicodedata.normalize("NFC", s).casefold().split())

    result = []
    for guard in rules:
        if not all(state.get(k) == v for k, v in guard.when.items()):
            continue
        for idx, scene in enumerate(c.scenes, 1):
            for line in re.split(r"[.!?;\n]", scene.text):
                line = key(line)
                where = line.find(key(guard.actor))
                if where >= 0 and any(key(bad) in line[where:] for bad in guard.forbid):
                    result.append(f"Cảnh {idx}, {guard.actor}: {guard.reason}")
    return result
