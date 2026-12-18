import json


def compact(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def planning(s):
    return (
        "Lập đề cương ngắn cho truyện sau. Giải thích rõ nhân quả, nguồn gốc từng vật chứng và động cơ. Không viết văn xuôi. "
        + compact(s.model_dump())
    )


def writing(s, plan, i, memory):
    ending = (
        "Giải đáp mọi bí ẩn. Không để tình tiết bỏ ngỏ. Kết bằng một hành động cụ thể."
        if i == s.chapters
        else "Chưa tiết lộ lời giải cuối. Dừng ở một phát hiện khiến người đọc muốn lật trang."
    )
    return f"""Viết chương {i}/{s.chapters} của {s.title}, khoảng {s.words} từ, 3 cảnh nối nhau. {s.style}
{ending}
text là văn truyện hoàn chỉnh, có hội thoại và hành động, không đánh số cảnh. visual chỉ mô tả hình minh họa. summary tóm tắt đúng sự kiện chương này, unresolved ghi câu hỏi còn mở hoặc 'Không'. Không lặp cảnh trước. Không dùng chữ Hán.
Đề cương: {compact(plan.model_dump())}
Ký ức: {compact(memory)}"""
