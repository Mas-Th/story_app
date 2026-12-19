# Từ kịch bản đến nhiều kiểu dựng

Xem [kho tài nguyên và cách dùng shared trong Plan v2](../DATA/02_shared_assets/README.md).

Chạy tại gốc youtube. Đầu vào là TXT theo quy ước 07 hoặc Job v1 chưa có direction. Plan v2 là tệp chỉ dẫn riêng. Lệnh direct ghép dữ liệu, kiểm tra tên cảnh, preset và ảnh trước khi tạo một Job v1 mở rộng. Bỏ --out để chỉ kiểm tra. Chọn tên tệp mới vì lệnh không ghi đè.

```bash
./direct.sh DATA/99_thu_nghiem/00_mau/15_tan_so_cua_ba/jobs/tan-so-cua-ba-0001.json --plan DATA/99_thu_nghiem/00_mau/radio.json --id radio-flat --mode 2d --out DATA/99_thu_nghiem/radio-flat.json
./direct.sh DATA/99_thu_nghiem/00_mau/15_tan_so_cua_ba/jobs/tan-so-cua-ba-0001.json --plan DATA/99_thu_nghiem/00_mau/radio.json --id radio-depth --mode 2.5d --out DATA/99_thu_nghiem/radio-depth.json
./preview.sh DATA/99_thu_nghiem/radio-depth.json
./versions.sh radio-depth
```

Không truyền --mode để từng cảnh theo shots, sau đó theo mode mặc định. Các bản độc lập cần id riêng. Muốn lưu lịch sử một phim thì dùng lại id sản xuất với tệp kế hoạch đã biên dịch mới. Với nhiều video, dùng queue.sh status, add các job đã biên dịch rồi run. Giữ plan ngoài thư mục nạp lô. Dùng lại produce.sh với đúng tệp để tiếp tục khi bị ngắt.

## Dữ liệu và giới hạn

- 09_knowledge chọn tối đa ba ghi chú khớp cụm từ trong tiêu đề, lời hoặc brief. Ghi chú chỉ bổ sung brief sản xuất. Đây là tìm kiếm từ khóa, chưa có embedding hay đọc PDF.
- 10_director ghép kế hoạch theo id cảnh. Mẫu radio.json dùng bối cảnh đồ họa minh họa. Các quyết định do người biên tập định nghĩa, không cần gọi lại Ollama.
- 11_characters dùng hồ sơ trong cast và danh sách characters ở từng cảnh. appearance bổ sung brief. Muốn hiện người trong ảnh, cần cung cấp plane hoặc tranh đã vẽ người. 12_environments dùng locations chung. image của bối cảnh ưu tiên hơn ảnh trong kịch bản. Khi thiếu ảnh, art chọn coast hoặc landscape.
- 13_layers nhận PNG tĩnh có alpha tại inbox của 04. Chuẩn bị nền sạch và các lớp cùng khung 16:9. Ví dụ một lớp trong layers là `{"image":"canh-cay.png","depth":0.8}`. Độ sâu lớn thì di chuyển nhiều hơn. Tối đa sáu lớp có độ sâu khác nhau trong (0,1]. Hệ thống cắt giữa về 1280 × 720, giữ alpha. Không tự tách nhân vật khỏi ảnh phẳng. 2D ghép các lớp cố định. 2.5D dùng chuyển động tương đối, ảnh riêng cần layers hoặc embers. Với embers đơn thuần, chỉ hạt sáng tạo lớp tiền cảnh.
- 14_camera dùng preset 06. camera ở cảnh thay toàn bộ camera mặc định. travel từ -6 đến 6 theo phần trăm chiều ngang. focus điều khiển điểm neo x,y từ 0 đến 1 và độ phóng start,end từ 1 đến 2. titles nhận classic, subtitle hoặc clean. grade nhận neutral, warm hoặc cool. Phụ đề ước tính theo từ và độ dài WAV.
- 15_sound hỗ trợ inherit, off, rain và silk. silk dùng target_seconds từ 15 đến 300, nhạc ngũ cung, giảm nền theo giọng và cue bell, drum, arrow hoặc silence. Cue chỉ áp dụng cho silk. Dùng voice_gain từ 0 đến 1 để chỉnh lời.
- 16_quality kiểm tra tài nguyên qua direct.sh. Sau khi dựng, review.py nhận đường dẫn job và so khớp bản hiện hành, kiểm tra giải mã và tương quan lời trong khoảng ±100 ms. Cần giữ WAV của bản dựng. Hỗ trợ timeline thường tối đa 300 giây. Phim gốc 112 dùng kiểm tra riêng.

Dựng thử hỗn hợp bằng `./preview.sh DATA/99_thu_nghiem/00_mau/studio-modes.json`. Các đầu ra nằm dưới 02_frontend_remotion/output theo id. Với 3D, giữ nhánh three hiện có, thêm bộ biên dịch cảnh và tài nguyên mô hình ở phiên bản sau. Không ghép three với direction trên cùng cảnh.
