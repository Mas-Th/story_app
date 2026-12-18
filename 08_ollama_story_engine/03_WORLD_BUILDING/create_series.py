from world import Series
from checkpoint import write
from paths import ROOT
import re


def create(name, title, idea, style, chapters, words, model):
    match = re.fullmatch(r"([1-9]\d+)_([a-z][a-z0-9_-]*)", name)
    if not match or int(match[1]) < 11:
        raise ValueError("Ví dụ tên bộ: 15_ben_song")
    if any(ROOT.parent.glob(match[1] + "_*")):
        raise ValueError("Số thư mục đã được dùng")
    if not title or not idea:
        raise ValueError("Cần --title và --idea")
    series = Series(
        id="s" + name.replace("_", "-"),
        title=title,
        idea=idea,
        style=style,
        chapters=chapters,
        words=words,
        model=model,
    )
    folder = ROOT.parent / name
    folder.mkdir()
    write(folder / "series.json", series.model_dump())
    (folder / "hide_ending").touch()
    print(folder)
