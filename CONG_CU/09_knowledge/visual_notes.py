"""Retrieve short production notes without changing narration."""
import re
import unicodedata
from pydantic import Field
from contracts_v1 import Strict


class Note(Strict):
    terms: list[str] = Field(min_length=1, max_length=20)
    text: str = Field(min_length=1, max_length=200)


def words(text):
    return " " + " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold())) + " "


def relevant(scene, notes):
    content = words(" ".join([scene.title, scene.text, scene.brief]))
    scored = []
    for note in notes:
        score = sum(bool(words(t).strip()) and words(t) in content for t in note.terms)
        if score:
            scored.append((score, note.text))
    return [text for _, text in sorted(scored, reverse=True)[:3]]
