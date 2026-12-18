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

contracts_v1.py định nghĩa Pydantic và sinh hai schema. pipeline.py điều phối. checkpoint.py giữ trạng thái. speech.py phụ trách API và retry mạng. video.py gọi Remotion và ffprobe. Mỗi worker chỉ ghi một job tại một thời điểm. Đầu ra không tự xóa và không có hàng đợi bền vững cho nhiều máy. [Quay lại sơ đồ](../README.md).

## Phiên bản

- `./versions.sh mien-suong` liệt kê phiên bản theo số giảm dần, giờ UTC, tình trạng checksum và bản trùng với final. `./versions.sh mien-suong --restore v001` kiểm tra bản lưu rồi chọn lại bản phát. Không sửa file nguồn. Khi chạy lại job hiện tại, CLI sẽ chọn bản khớp nội dung của job đó.
- `versions/v001.mp4` là bản lưu độc lập. File JSON cùng tên ghi thời điểm, SHA-256, khóa đầu vào, job, timeline và kết quả kiểm tra. Với Nguyệt Lâu có thêm film.json và phụ đề. `current.json` ghi phiên bản đang phát. `state.json` ghi tiến độ và lỗi lần chạy gần nhất.
- Sau khi chuẩn bị, releases.py tìm theo khóa gồm timeline, mã dựng, cấu hình và checksum tài nguyên. Nếu khớp, dùng lại phiên bản kể cả khi final.mp4 bị mất. Nếu bản lưu hỏng, bỏ qua và giữ nguyên tệp đó. Số mới tiếp nối số lớn nhất kể cả khi có tệp dở dang. Thành phần 07/video.py theo dõi tiến độ, kiểm tra và dừng nhóm tiến trình con khi ngắt.
- Bản mới chỉ được công bố sau khi kiểm tra ứng viên. Ctrl+C dừng với mã 130 và trạng thái cancelled. Không chạy tiếp bước ghép. Lệnh cũ sẽ dùng lại các bước đủ điều kiện rồi dựng lại bước bị ngắt từ đầu. Bản cũ đã có từ trước khi cài được lưu lần đầu, ưu tiên bảo toàn khi chưa biết khóa.
- Phục hồi chỉ thay MP4 và thông tin bản hiện hành. Tệp nguồn, ảnh, môi trường, WAV và các checkpoint làm việc giữ nguyên. Sao lưu cả kho ảnh nguồn, mã nguồn và output riêng nếu cần tái dựng lâu dài.

## Hàng đợi local

| Lệnh tại ~/youtube | Hiệu lực |
|---|---|
| `./queue.sh add thu-muc/` | Đọc các tệp .json và .txt trực tiếp trong thư mục, không đi sâu |
| `./queue.sh add a.json b.txt` | Nạp nhiều đầu vào trong một giao dịch |
| `./queue.sh status` | 50 job gần nhất, gồm số thứ tự, id, bước kế tiếp, mã lô, kết quả hoặc lỗi |
| `./queue.sh run` | Xử lý mọi job đang chờ tại lúc bắt đầu bằng CLI |
| `./queue.sh resume MA_LO` | Chạy tiếp lô dở sau khi tiến trình cũ đã thoát |
| `./queue.sh retry SO_THU_TU` | Đưa bản đầu vào của job failed vào hàng chờ. Chạy run hoặc WF1 sau đó |

Thay MA_LO, SO_THU_TU và tên tệp trong ví dụ bằng dữ liệu thực. Với n8n, dùng WF1_Write sau khi add thay cho run. Không cần bấm WF2_Image. Khi không còn job chờ, WF1 xử lý job mặc định, còn run báo hàng đợi trống.

### Đầu vào TXT

Tên tệp không đuôi là id, dùng 1–48 ký tự Latin không dấu, số, gạch ngang hoặc gạch dưới. Lưu UTF-8. Dòng bắt đầu bằng dấu # và khoảng trắng đặt tiêu đề cho các cảnh tiếp theo, tối đa 42 ký tự. Mỗi dòng nội dung không trống là một cảnh, đoạn dài tự chia theo từ khoảng 380 ký tự. Tối đa 300 cảnh mỗi job. Không cần API viết truyện. Ví dụ `dem-trang.txt`

```text
# Trăng trên hồ
Mặt hồ phẳng lặng.
Bên bờ, một chiếc thuyền vừa cập bến.
```

Đặt dem-trang-001.png và dem-trang-002.jpg trong inbox của 04 trước khi nạp. Cũng nhận .jpeg và .webp. Nếu không có ảnh đi kèm, TXT dùng nền đồ họa mặc định. Nếu JSON chỉ định rõ một ảnh thiếu, job dừng ở bước kiểm nguồn. Dùng JSON khi cần điều khiển giọng, hiệu ứng hoặc thời gian nghỉ. Nếu một file không hợp lệ ở lúc add, cả lượt nạp được hoàn tác. Khi sửa nội dung job lỗi hãy add lại tệp đã sửa thay vì retry bản cũ.

### Tài nguyên và khôi phục

- 07/batch.py lưu hàng đợi trong 02_frontend_remotion/output/.queue/queue.sqlite bằng SQLite WAL. Giữ riêng tư vì có lời dẫn. Một id chỉ được chờ hoặc xử lý một lần. Mỗi lô có thư mục nhật ký riêng. 07/worker.py chạy công việc từng bước và sử dụng lại pipeline chung.
- Các video trong cùng bước chạy đồng thời. Bước tiếp theo chờ bước trước kết thúc. Giới hạn dựa trên số luồng CPU và RAM còn khả dụng. Tối đa 4 tiến trình chuẩn hóa ảnh của các job khác nhau, 2 luồng công việc gửi yêu cầu âm thanh, 2 video dựng cùng lúc. Một engine TTS nhận tuần tự. Giới hạn số tiến trình không phải hạn mức bộ nhớ cứng.
- Khóa .pipeline.lock điều phối mỗi đợt công việc. .bundle.lock chỉ khóa lúc Remotion đóng gói để tránh tranh chấp bộ nhớ đệm. Mỗi render chung tối đa 2 luồng Remotion, Nguyệt Lâu 5. Phim 12 ghép phụ đề và âm thanh với H.264 VAAPI trên Intel. Khi không khả dụng hoặc bản mã hóa không qua kiểm tra, chuyển sang libx264. Không ép dựng lại bản đã xác nhận chỉ vì thay bộ mã hóa.
- Nếu bị ngắt giữa chừng, không xóa cơ sở dữ liệu hoặc tệp khóa. Chờ worker cũ thoát, kiểm tra status rồi resume. Job đã hoàn tất một bước không làm lại bước đó. Các tệp đầu vào cần giữ ổn định đến cuối lô. Có lỗi trong một job thì job khác vẫn chạy. Xem kết quả ở output/<id>/final.mp4 và current.json.
