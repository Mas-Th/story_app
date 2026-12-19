from world import Series
from checkpoint import write
from paths import ROOT
import re


def create(name, title, idea, style, chapters, words, model, use_empty=False):
    match = re.fullmatch(r"([1-9]\d+)_([a-z][a-z0-9_-]*)", name)
    if not match or int(match[1]) < 11:
        raise ValueError("Ví dụ tên bộ: 15_ben_song")
    base = ROOT.parent / "NOI_DUNG"
    base.mkdir(exist_ok=True)
    folder = base / name
    existing = list(base.glob(match[1] + "_*"))
    reuse = (use_empty and existing == [folder] and not folder.is_symlink()
             and folder.is_dir() and not any(folder.iterdir()))
    if existing and not reuse:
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
    if not reuse:
        folder.mkdir()
    write(folder / "series.json", series.model_dump())
    (folder / "hide_ending").touch()
    print(folder)
