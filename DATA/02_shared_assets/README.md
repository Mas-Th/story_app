# Kho tài nguyên dùng chung

Trong [Studio](http://127.0.0.1:3000/), mở **00-Kho-tai-nguyen**. [Kho-Tranh](http://127.0.0.1:3000/Kho-Tranh) hiện tối đa sáu tranh mỗi trang, tự chuyển sau sáu giây phát. Kéo timeline để chọn trang. [Kho-Camera](http://127.0.0.1:3000/Kho-Camera) chạy lần lượt từng mẫu máy quay trên cùng cảnh. Nghe [nhạc mưa](http://127.0.0.1:3000/Kho-Nhac-loi-hen-moc-lan) sau khi chuẩn bị phim mẫu tương ứng.

## Tìm và sử dụng

- [tranh](tranh/) và [nhac](nhac/) mở bản đã xử lý theo tên dễ đọc. Phần cuối tên là tám ký tự đầu của SHA-256. Tệp cũ có thể còn lại để tra cứu.
- [presets.json](presets.json) định nghĩa ID của nhân vật, bối cảnh, camera và âm thanh. Các tên ảnh trỏ về inbox của 04. Hồ sơ nhân vật bổ sung mô tả tranh. Nếu muốn hiện nhân vật riêng, bổ sung plane với image PNG trong suốt và depth.
- [index.json](index.json) là danh mục tự sinh theo nội dung. Tìm tên job, tên ảnh hoặc mã băm để xem các nơi sử dụng trong những bộ đã chuẩn bị. [media](media/) trỏ đến các tệp phục vụ Studio. Thư mục thử nghiệm nằm riêng.
- Dùng `./data.sh` sau khi thêm bộ hoặc đổi preset để làm mới thư viện. Các job đã biên dịch giữ nguyên thông số cũ. Muốn áp dụng preset mới, biên dịch lại thành tệp mới rồi dùng preview.sh.

## Tạo bản xem theo ID

Dùng mẫu [shared.json](../99_thu_nghiem/00_mau/shared.json) với trường shared bật. Đặt location theo ID tranh hoặc đồ họa, camera theo ID máy quay, sound theo ID âm thanh. Có thể đặt lại ở từng cảnh đối với camera, nhân vật và bối cảnh. Hồ sơ cục bộ cùng tên được ưu tiên. Mẫu co-phong cần target_seconds từ 15 đến 300. Ảnh phẳng ở chế độ 2.5d cần lớp PNG hoặc embers.

```bash
./direct.sh DATA/99_thu_nghiem/00_mau/15_tan_so_cua_ba/jobs/tan-so-cua-ba-0001.json --plan DATA/99_thu_nghiem/00_mau/shared.json --id thu-kho-115-b --out DATA/99_thu_nghiem/thu-kho-115-b.json
./preview.sh DATA/99_thu_nghiem/thu-kho-115-b.json
```

Bản đầu vào trên là mẫu đã công khai. Đặt tên mới cho mỗi lượt thử.

## Cách lưu

Cảnh dùng chung ảnh đã chuẩn hóa, lớp PNG và WAV qua liên kết cứng trên cùng hệ thống tệp. Kho kiểm tra SHA-256 khi tái sử dụng. Bộ nhớ đệm ảnh phụ thuộc vào tệp nguồn và mã chuyển đổi. Lời đọc dùng khóa hiện hành gồm phiên bản thư viện, văn bản và voice_id. Nhạc silk dùng mốc cảnh và hiệu ứng. Nhạc rain dùng chung một vòng nhạc.

Các bản dẫn xuất chỉ đọc. Không đổi quyền để sửa trực tiếp vì nhiều đường dẫn có thể trỏ tới cùng dữ liệu. Khi cần ảnh riêng, thêm tệp mới vào inbox 04, tạo ID mới trong presets.json rồi biên dịch kế hoạch. Giữ bản gốc, không sửa versions hay state. Để sao lưu cả liên kết cứng và liên kết tượng trưng, sao lưu toàn bộ dự án với công cụ hỗ trợ hai loại liên kết này.
