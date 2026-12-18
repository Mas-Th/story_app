import re


def check(c, series, history):
    issues = []
    words = len(c.prose.split())
    if not series.words * 0.55 <= words <= series.words * 1.65:
        issues.append(f"Số từ {words}, cần khoảng {series.words}")
    if re.search("[一-鿿]", c.prose):
        issues.append("Còn chữ Hán")
    paragraphs = [x.text.casefold() for x in c.scenes]
    previous = {s.text.casefold() for old in history for s in old.scenes}
    if len(set(paragraphs)) != len(paragraphs) or previous.intersection(paragraphs):
        issues.append("Cảnh trùng lặp")
    if any(max(map(len, p.split())) > 480 for p in paragraphs):
        issues.append("Từ quá dài để gửi TTS")
    return issues
