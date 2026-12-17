# Bắt đầu tại đây

1. Đọc [luồng tổng thể](README.md) và [quy trình tiếp quản](07_tai_lieu_va_quy_trinh_agent/README.md). Chạy `git status --short`, kiểm tra các job trong `02_frontend_remotion/output/*/state.json`. Xác nhận đúng id và file đầu vào trước khi ghi.
2. Dùng `./produce.sh <job.json>` cho cả chạy mới và tiếp tục. Nếu có tiến trình đang chạy, xem log của job. Khóa tự giải phóng khi tiến trình thoát. Không xóa file khóa để mở phiên cạnh tranh.
3. Nếu chưa có job, sao chép [mẫu](07_tai_lieu_va_quy_trinh_agent/examples/demo.json) sang thư mục dự án nội dung, đặt id mới. Không ghi đè bản gốc của người dùng. Chỉ dùng hình ảnh và giọng được phép.
4. Sửa ở nơi sở hữu hợp đồng. Khi thay đổi schema, chạy `01_backend_tts/.venv/bin/python 07_tai_lieu_va_quy_trinh_agent/contracts_v1.py` rồi kiểm tra kiểu bên 02, client API, ví dụ và tài liệu. Thay đổi không tương thích cần phiên bản mới.
5. Chạy `./verify.sh` và thử dựng job liên quan. Kiểm tra MP4, trạng thái và log. Khi bàn giao ghi đường dẫn job, bước cuối, lỗi, thay đổi chưa lưu Git và lệnh chạy tiếp. Không tự bật workflow thật, gửi tệp ra ngoài hoặc công khai cổng.
