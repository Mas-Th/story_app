# Một đêm ở Nguyệt Lâu

Chạy tại ~/youtube. Cần 24 cảnh có ảnh, chín ảnh NL00.png đến NL08.png ở inbox của 04, FFmpeg có libass, font Noto Sans và Noto Serif, numpy, scipy, soundfile và môi trường của 01–02.

```bash
bash NOI_DUNG/112_nguyet_lau/build.sh
./versions.sh nguyet-lau
./versions.sh nguyet-lau --restore v001
```

build.sh, picture.sh và finish.sh đều gọi cùng pipeline để bảo vệ bản cũ. Các lệnh tương thích picture.sh và finish.sh cũng chạy kiểm tra toàn quy trình. Muốn chỉ chuẩn bị ảnh và WAV, dùng `bash NOI_DUNG/112_nguyet_lau/build.sh --prepare-only`.

1. CLI nhận dạng id nguyet-lau và dùng bố cục riêng. edit.py căn mốc giọng, góc máy, tạo film.json và film.srt cho phim 180 giây. Tên phim và chuyển động được biên tập trong films/NguyetLau.tsx và edit.py. Đổi thời lượng lời cần kiểm tra lại các hiệu ứng theo mốc trong score.py.
2. Nếu có bản khớp, hệ thống kiểm tra SHA-256 rồi dùng lại. Nếu cần dựng mới, 07/film.py gọi Remotion tạo picture.mp4, score.py phối mix.wav. Khi bị ngắt, bước hoàn tất và còn khớp được giữ lại. Không ghép hình sau khi render thất bại.
3. FFmpeg tạo ứng viên trong thư mục tạm. Hệ thống kiểm tra 5.400 khung hình, 180 giây, H.264, AAC, giải mã và đối chiếu tín hiệu 24 lời đọc. Sau đó mới lưu phiên bản và cập nhật final.mp4.
4. Xem `02_frontend_remotion/output/112_nguyet_lau/phim/nguyet-lau/`. state.json ghi lần chạy gần nhất. current.json và film-state.json mô tả bản phát hiện hành. Các tệp film.srt và film.json ở ngoài versions là dữ liệu đang biên tập. Khi phục hồi bản cũ, lấy phụ đề khớp từ trường subtitles của phiên bản tương ứng.

Việc viết truyện và chuẩn bị tranh vẫn do người biên tập cùng Codex thực hiện. Workflow n8n tùy chọn gọi CLI, không tự gọi Codex. [Tài liệu chung](../07_tai_lieu_va_quy_trinh_agent/README.md#phiên-bản).
