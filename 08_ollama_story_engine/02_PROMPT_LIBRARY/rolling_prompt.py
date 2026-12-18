from prompts import compact


def rolling_prompt(s, plan, i, beat, packet):
    return f"""Viết chương {i}/{s.chapters} truyện {s.title}, khoảng {s.words} từ, ba cảnh ngắn nối nhau. {s.style}
Bối cảnh: {plan.world.place_time}. {plan.world.constraints}
Nhân vật: {compact([x.model_dump() for x in plan.characters])}
Bàn giao (chỉ để tham khảo, không chép vào lời kể): {compact(packet)}
Nhiệm vụ duy nhất của chương: {beat}
Bắt đầu ngay sau hành động cuối chương trước. Tôn trọng thương tích, vật chứng, vị trí và quan hệ đã xác nhận. Dùng chi tiết cụ thể thay cho lời bình. Viết đối thoại bằng gạch ngang, không mô tả cách xưng hô. Không nhắc chương, chỉ dẫn hay JSON trong truyện. Chỉ kể đến điểm dừng, không tự thêm kết cục.
text là văn truyện, visual là mô tả tranh, summary là sự kiện thực sự đã xảy ra, unresolved là câu hỏi chưa giải hoặc Không. Mọi trường bằng tiếng Việt."""
