# Bắt đầu tại đây

1. Phiên mới chạy `./local.sh` trước. Lệnh đã kiểm tra Git, các state.json, khóa và hàng đợi. Xác nhận id và đầu vào. Xem [bản đồ](PROJECT_MAP.md) khi cần. Chỉ mở phần liên quan của README.md và 07_tai_lieu_va_quy_trinh_agent/README.md khi sửa hệ thống, xử lý lỗi hoặc chưa rõ luồng. Ưu tiên trạng thái thực và yêu cầu mới hơn ghi chú.
   Ghim trước việc dài, khi đổi công việc hoặc bàn giao bằng `./local.sh pin --series THU_MUC_BO --job DUONG_DAN --note "Tiến độ và bước kế"` (có thể bỏ một trong hai tham số nguồn). Giữ CURRENT_STATE.json ngoài Git. Chỉ chạy lại khi được yêu cầu. Ưu tiên lệnh local và log tóm tắt.
2. Dùng `./produce.sh <job.json>` cho cả chạy mới và tiếp tục. Nếu có tiến trình đang chạy, xem log của job. Khóa tự giải phóng khi tiến trình thoát. Không xóa file khóa để mở phiên cạnh tranh.
3. Nếu chưa có job, sao chép [mẫu](07_tai_lieu_va_quy_trinh_agent/examples/demo.json) sang thư mục dự án nội dung, đặt id mới. Không ghi đè bản gốc của người dùng. Chỉ dùng hình ảnh và giọng được phép.
4. Sửa ở nơi sở hữu hợp đồng. Khi thay đổi schema, chạy `01_backend_tts/.venv/bin/python 07_tai_lieu_va_quy_trinh_agent/contracts_v1.py` rồi kiểm tra kiểu bên 02, client API, ví dụ và tài liệu. Thay đổi không tương thích cần phiên bản mới.
5. Chạy `./verify.sh` và thử dựng job liên quan. Kiểm tra MP4, trạng thái và log. Khi bàn giao ghi đường dẫn job, bước cuối, lỗi, thay đổi chưa lưu Git và lệnh chạy tiếp. Không tự bật workflow thật, gửi tệp ra ngoài hoặc công khai cổng.

## Bảo toàn phiên bản

- Xem `./versions.sh <id>` trước khi thay đổi bản hiện hành. Dùng `bash NOI_DUNG/112_nguyet_lau/build.sh` cho Nguyệt Lâu. Mọi lệnh sản xuất chạy qua pipeline.py và cùng một khóa.
- Không dùng FFmpeg hoặc Remotion ghi trực tiếp vào final.mp4 hay versions/. Lưu video ứng viên ở tệp tạm riêng, kiểm tra xong mới chuyển sang bản hiện hành.
- Khi bị ngắt, đọc state.json và logs/. Chạy lại lệnh cũ để dùng lại các bước có SHA-256 khớp. Không tự phục hồi bản cũ nếu người dùng chưa chọn. Trạng thái restored cho biết người dùng đã chọn bản phát khác với job đang biên tập.
- Khi bàn giao ghi cả id, active_version và đường dẫn. Không đưa video, ảnh nguồn hoặc cache vào Git. Hợp đồng chung ở 07.

## Khi có nhiều video

Kiểm tra `./queue.sh status` trước. Dùng `./queue.sh add <thư-mục>` rồi chạy WF1_Write hoặc `./queue.sh run`. Không tự phát động cả hai cho cùng một lô. WF2_Image là workflow con. Nếu lô bị ngắt, xác nhận tiến trình trước đã thoát rồi dùng `./queue.sh resume <mã-lô>`. Nếu một job đã failed, xử lý nguyên nhân rồi `./queue.sh retry <số>` và chạy lô mới. Không sửa trực tiếp SQLite, không chạy lệnh dựa trên lời thoại. Khâu sáng tạo của Codex là biên tập, tạo tranh khi thiếu và duyệt chất lượng theo yêu cầu. Máy local tự làm các việc lặp lại.

Không dùng ComfyUI trong luồng sản xuất. Giữ thử nghiệm cũ trong DATA/99_thu_nghiem, ngoài Git. Chỉ lấy tranh đã duyệt từ inbox của 04 hoặc dùng đồ họa Remotion.

Dùng `./queue.sh inspect MA_LO` để đọc biên nhận. Với trạng thái waiting, kiểm tra tài nguyên rồi dùng `./queue.sh resume MA_LO`. Chỉ xác nhận toàn bộ lô khi status là done. Xem mục Chờ, nhận kết quả và tiếp quản trong 07.

## Truyện với Ollama

Đọc 08_ollama_story_engine/README.md và docs/architecture.md bên trong 08. Chỉ lưu hệ thống trong 08. Tạo bộ ở số trống từ 111 trở đi bằng story.sh init. Xem status trước khi chạy lại. Không ghi đè tác phẩm hoặc gọi enqueue khi người dùng chỉ yêu cầu viết và kiểm tra. Phân biệt bản Qwen với bản do biên tập viên sửa.
