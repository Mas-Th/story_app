from world import Record, Field
from prompts import compact


class Review(Record):
    issues: list[str] = Field(max_length=4)
    verdict: str = Field(max_length=240)


def review(plan, c, memory, final):
    return f"""Kiểm tra bản thảo tiếng Việt. Đây là {"chương cuối" if final else "chương chưa kết"}. Tìm mâu thuẫn cụ thể về nhân vật, đồ vật, thời gian, lời thoại, câu văn tối nghĩa. Không đòi giải đáp sớm. issues chỉ ghi lỗi cần sửa, nếu không có trả []. verdict một nhận xét ngắn. Kế hoạch {compact(plan.model_dump())}. Trước đó {compact(memory)}. Bản thảo: {c.prose}"""
