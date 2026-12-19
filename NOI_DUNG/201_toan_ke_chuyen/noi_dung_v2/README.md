# Dữ liệu toán học mở rộng

## Phân vùng
- ../ke_hoach_mo_rong.json: danh mục và mã bài.
- knowledge.json: 108 mục kiến thức nháp, định nghĩa, ví dụ, mô tả hình.
- lesson.schema.json: hợp đồng nguồn bài học độc lập với job v1.
- Tương lai: lessons/lop_XX/bai_YY.json (kịch bản đã biên tập), visuals/ (đặc tả hình có cấu trúc), review/ (biên nhận duyệt), exports/ (job sinh ra, không ghi đè).
- Giữ nguyên bài 01, công cụ cũ và video đã sản xuất.

## Quy trình
1. Đối chiếu từng chủ đề với chương trình GDPT 2018 và sửa định nghĩa, điều kiện, ví dụ nếu cần.
2. Biên tập mỗi mục thành 4–7 cảnh theo schema: mở đầu, trực quan, định nghĩa, ví dụ, thử sức, đáp án, tổng kết. Có thể gộp cảnh phù hợp. Không đọc nguyên công thức ký hiệu bằng TTS; viết lời đọc tự nhiên.
3. Mỗi câu hỏi có đáp án và giải thích; không hiển thị đáp án trước khi hết thời gian suy nghĩ. Mục tiêu 1–3 phút, linh hoạt theo độ khó.
4. Kiểm tra toán, chương trình và hình độc lập. Chỉ xuất job sản xuất khi đã duyệt cả ba.
5. Adapter chuyển dữ liệu nguồn sang Job v1, kiểm tra contracts_v1.Job.model_validate. Không thay đổi schema chung nếu chưa cần.
6. Codex bổ sung renderer điều khiển bằng dữ liệu, định tuyến theo mã lớp + bài + cảnh, không dùng hình bài 01 cho bài mới. Giữ renderer cũ tương thích.
7. Kiểm thử ./verify.sh và một job mỗi nhóm tuổi trước khi đưa vào queue.sh. Không ghi trực tiếp final.mp4.

## Hướng hình ảnh
- Lớp 1–3: vật đếm, nhân vật Mi/Mít, màu sáng, chữ lớn.
- Lớp 4–5: thanh phân số, lưới, hình ghép, đo lường.
- Lớp 6–9: trục số, bảng, hình học, biểu thức biến đổi.
- Lớp 10–12: đồ thị, vectơ, hình không gian, công thức từng bước.
- Tái sử dụng SVG và chuyển động Remotion, không cần GPU. Màu sắc không phải dấu hiệu duy nhất; có nhãn và ký hiệu. Không minh họa sai tỉ lệ hoặc sai quan hệ toán học. Không dùng chuyển động ngẫu nhiên theo thời gian thực.
- Tách lời thoại, chữ trên màn hình, hình, nhịp xuất hiện và thời gian chờ. Hình phải đồng bộ với lời đọc.
- Không tự động duyệt các mục knowledge.json; đây chưa phải kịch bản hoàn chỉnh.

## Bàn giao
Nhánh math-201-expansion chỉ chứa dữ liệu nguồn và hợp đồng mới; chưa tích hợp renderer, adapter, mục lục hoặc kiểm thử local. Không enqueue cả thư mục trước khi hoàn thành các bước trên.
