# 07 · Điều phối và tiếp quản

## Từ đầu vào đến kết quả

1. Sao chép [demo.json](examples/demo.json) sang một file riêng. Dùng [Job v1](contracts/job.v1.json) làm chuẩn. Mỗi video có một id ổn định, mỗi cảnh có id duy nhất. Trình tự mảng là trình tự phát. Không dùng chung id cho hai dự án.
2. Chọn voice_id từ API 01 hoặc bỏ qua. Mỗi cảnh gồm title tối đa 42 ký tự, text 1–500 ký tự. Chia đoạn dài tại dấu câu. Tùy chọn image, brief, three, motion và pause_ms từ 0 đến 5000. Không đặt đồng thời image và three=true.
3. Chạy từ gốc bằng `./produce.sh <job.json> --prepare-only` nếu muốn duyệt trước. Nếu muốn chạy trọn vòng, bỏ cờ này. CLI tự mở TTS tạm ở 127.0.0.1:8000 khi cần và chỉ dừng tiến trình nó mở. Nên dùng API đang chạy nếu đã cấu hình .env riêng vì API tạm thừa hưởng môi trường shell.
4. Kiểm tra `02_frontend_remotion/output/<id>/state.json`. Sau khi done, mở final.mp4 nghe thử giọng, xem ảnh cắt và chữ. Chưa có bước đăng YouTube.

```mermaid
stateDiagram-v2
    [*] --> running
    running --> failed: lỗi
    running --> cancelled: Ctrl+C
    cancelled --> running: tiếp tục
    done --> restored: chọn phiên bản
    restored --> running: chạy job
    running --> prepared: chỉ chuẩn bị
    prepared --> running: chạy đầy đủ
    failed --> running: sửa lỗi rồi chạy lại
    running --> done: ffprobe đạt
    done --> running: kiểm tra cache hoặc đổi đầu vào
```

## Các tệp cần đọc khi tiếp quản

| Tệp trong output/<id> | Ý nghĩa |
|---|---|
| job.json | Ảnh chụp đầu vào đã qua kiểm tra và điền mặc định |
| state.json | status, current, error và steps gồm khóa đầu vào, SHA-256 đầu ra |
| timeline.json | [Timeline v1](contracts/timeline.v1.json) dành cho 02, gồm asset tương đối và số khung |
| logs/tts.log | Nhật ký API tạm. API mở sẵn ghi vào logs/01_backend_tts.log khi chạy cả nhóm |
| logs/build-*.log | Nhật ký riêng của từng lần chạy, đường dẫn trong state.json |
| final.mp4 | Bản thành công được chọn. Có thể là bản cũ nếu lần mới thất bại |

```bash
cd ~/youtube
job=02_frontend_remotion/output/mien-suong
cat "$job/state.json"
tail -n 20 "$(ls -t "$job"/logs/build-*.log | head -1)"
./produce.sh "$job/job.json"
ffprobe -v error -show_entries stream=codec_name,width,height,nb_frames "$job/final.mp4"
```

## Phục hồi theo trạng thái

- Không có state mới khi JSON đầu vào không hợp lệ. Đọc lỗi CLI, sửa file nguồn rồi chạy lại. Đối chiếu với job.json trước khi tiếp tục công việc của người khác.
- Nếu running sau mất điện, kiểm tra `lslocks | grep .pipeline.lock` và tiến trình render trước khi chạy lại. Khi không còn tiến trình, dùng lại đúng lệnh. Không sửa SHA, không lấy file partial làm kết quả.
- validate hoặc image lỗi thì kiểm tra inbox, định dạng và tên motion. audio lỗi thì kiểm tra giọng, model, mạng và trạng thái API. 07 chờ kết quả từng câu và thử tối đa 3 lượt với 429, 502, 504, lỗi kết nối hoặc WAV không hợp lệ. Chờ tối đa 300 giây mỗi lần đọc HTTP. 503 đã qua retry bên 01, giữ checkpoint để xử lý nguyên nhân.
- render lỗi thì đọc nhật ký trong logs/ và kiểm tra node, trình duyệt, swangle, dung lượng. Chạy lại từ đầu bước render. Không khôi phục giữa một frame. Chỉ nhận MP4 H.264, AAC, 1280 × 720, 30 fps, đúng tổng số frame.
- Mỗi cảnh chiếm `ceil((samples + 48 × pause_ms) / 1600)` frame ở 48 kHz. Khoảng nghỉ cuối mặc định 300 ms. Đổi lời hoặc giọng sẽ tính lại WAV tương ứng. Đổi ảnh, chuyển động, tiêu đề hoặc mã dựng không yêu cầu tạo lại lời.
- File hỏng hoặc mất sẽ được tạo lại nếu SHA không khớp. Nếu state.json hỏng, sao lưu thư mục job, đổi tên riêng file state hỏng và chạy lại từ job.json. Giữ nguyên bản gốc. Sau khi đổi id, các tệp của id cũ vẫn còn.

## Mở rộng có kiểm soát

contracts_v1.py định nghĩa Pydantic và sinh hai schema. pipeline.py điều phối. checkpoint.py giữ trạng thái. speech.py phụ trách API và retry mạng. video.py gọi Remotion và ffprobe. Mỗi pipeline chỉ ghi một job tại một thời điểm. Đầu ra không tự xóa và không có hàng đợi bền vững cho nhiều máy. [Quay lại sơ đồ](../README.md).

## Phiên bản

- `./versions.sh mien-suong` liệt kê phiên bản theo số giảm dần, giờ UTC, tình trạng checksum và bản trùng với final. `./versions.sh mien-suong --restore v001` kiểm tra bản lưu rồi chọn lại bản phát. Không sửa file nguồn. Khi chạy lại job hiện tại, CLI sẽ chọn bản khớp nội dung của job đó.
- `versions/v001.mp4` là bản lưu độc lập. File JSON cùng tên ghi thời điểm, SHA-256, khóa đầu vào, job, timeline và kết quả kiểm tra. Với Nguyệt Lâu có thêm film.json và phụ đề. `current.json` ghi phiên bản đang phát. `state.json` ghi tiến độ và lỗi lần chạy gần nhất.
- Sau khi chuẩn bị, releases.py tìm theo khóa gồm timeline, mã dựng, cấu hình và checksum tài nguyên. Nếu khớp, dùng lại phiên bản kể cả khi final.mp4 bị mất. Nếu bản lưu hỏng, bỏ qua và giữ nguyên tệp đó. Số mới tiếp nối số lớn nhất kể cả khi có tệp dở dang. Thành phần 07/video.py theo dõi tiến độ, kiểm tra và dừng nhóm tiến trình con khi ngắt.
- Bản mới chỉ được công bố sau khi kiểm tra ứng viên. Ctrl+C dừng với mã 130 và trạng thái cancelled. Không chạy tiếp bước ghép. Lệnh cũ sẽ dùng lại các bước đủ điều kiện rồi dựng lại bước bị ngắt từ đầu. Bản cũ đã có từ trước khi cài được lưu lần đầu, ưu tiên bảo toàn khi chưa biết khóa.
- Phục hồi chỉ thay MP4 và thông tin bản hiện hành. Tệp nguồn, ảnh, môi trường, WAV và các checkpoint làm việc giữ nguyên. Sao lưu cả kho ảnh nguồn, mã nguồn và output riêng nếu cần tái dựng lâu dài.
