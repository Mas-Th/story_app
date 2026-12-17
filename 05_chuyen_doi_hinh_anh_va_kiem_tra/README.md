# 05 · Kiểm tra ảnh

Luồng xử lý gồm đọc ảnh từ 04 → kiểm tra định dạng → xoay theo EXIF → ghép alpha lên nền xanh đậm → cắt giữa theo 16:9 → lấy mẫu Lanczos → kiểm tra JPEG RGB 1280 × 720.

Chấp nhận PNG, JPEG và WebP tĩnh có cạnh ngắn từ 128 px và tối đa 36 triệu điểm ảnh. Ảnh dọc có thể mất chi tiết ở trên và dưới. Kiểm tra vùng chủ thể trước khi dùng. Nguồn giữ nguyên. Biểu tượng và chữ nên đưa vào lớp 04_ELEMENT_ENGINE hoặc 09_POST_PRODUCTION trong 02.

Gọi bằng `./produce.sh <job.json> --prepare-only` từ gốc. Hàm normalize trong images.py chỉ đảm nhiệm chuyển đổi. 07 kiểm tra SHA-256 và đổi tên file tạm sang `public/asset/<job>/<scene>.jpg`.
