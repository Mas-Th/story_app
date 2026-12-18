# Chọn bộ trong Studio

[Kho tài nguyên dùng chung](02_shared_assets/README.md) · [Xem tranh](http://127.0.0.1:3000/Kho-Tranh) · [Xem camera](http://127.0.0.1:3000/Kho-Camera)

Mở [Studio](http://127.0.0.1:3000/), chọn Compositions bên trái, mở nhóm theo số bộ, chọn chương và nhấn Space. Nếu tab đã mở từ trước, tải lại trang. Tên tại thanh bên viết không dấu theo giới hạn của Remotion. MyComp theo lựa chọn gần nhất của preview.sh. Bấm một chương trong Studio chỉ đổi phần đang xem trên tab đó.

| Bộ | Mở trực tiếp |
|---|---|
| 112 | [Một đêm ở Nguyệt Lâu](http://127.0.0.1:3000/Bo-112-Phim) |
| 113 | [Lời hẹn Mộc Lan](http://127.0.0.1:3000/Bo-113-Phim) |
| 114 | [01 Người mặc áo của tôi](http://127.0.0.1:3000/Bo-114-Chuong-01) · [02 Một người nhỏ](http://127.0.0.1:3000/Bo-114-Chuong-02) |

Sau khi thêm bộ, chạy `./data.sh` để cập nhật danh mục. Khi chương mới chưa có giọng, dùng `./preview.sh SỐ_BỘ SỐ_CHƯƠNG` một lần để chuẩn bị. Thư viện lấy job gốc của phim và approved/jobs của truyện. Các tệp active.ts và catalog.ts trong 01_VIDEO_CONFIG được tạo tự động. Không cần tự sửa hai tệp này.

## Mở dữ liệu bằng trình quản lý tệp

- [00_dang_xem](00_dang_xem/) mở bộ được nạp vào Studio gần nhất. [Mở MyComp](http://127.0.0.1:3000/MyComp).
- [01_bo](01_bo/) xếp từng dự án theo số. Các bộ mới nằm trên máy người biên tập. Khi tải mã từ Git chỉ có các mẫu đã công khai.
- [99_thu_nghiem](99_thu_nghiem/) chứa bản thử theo ID. Xem [00_mau](99_thu_nghiem/00_mau/) để lấy kịch bản và kế hoạch mẫu. Bản so sánh của bộ 115 nằm trong tan-so-cua-ba-baseline.

## Bên trong một bộ

| Thư mục hoặc tệp | Mở khi cần |
|---|---|
| 01_nguon | Tệp dự án, đề cương và mã dựng riêng |
| 02_truyen.md | Đọc bản duyệt |
| 03_chuong | Xem từng bản nháp và kết quả biên tập |
| 04_job.json hoặc 04_job_da_duyet | Chọn kịch bản hoặc chương |
| 05_anh_goc | Xem tranh được tham chiếu |
| 06_anh_va_giong | JPG, lớp PNG, WAV theo id cảnh |
| 07_timeline | Thứ tự cảnh và số khung hình |
| 08_ket_qua | Trạng thái, nhật ký và các phiên bản nếu có |
| 09_mo_ta | Mô tả tranh theo cảnh |

Mục chỉ hiện khi đã có dữ liệu. Các liên kết mở tệp thật. Sửa tệp qua liên kết sẽ sửa cả bản nguồn. Khi làm phiên bản riêng, dùng tên ảnh mới trong inbox 04. Đừng sửa trực tiếp bản duyệt hay tệp sinh tự động.

## Chọn nhanh tại thư mục youtube

```bash
./data.sh
./preview.sh DATA/99_thu_nghiem/00_mau/studio-modes.json
./preview.sh 114 1
```

Dòng đầu cập nhật danh mục. Dòng thứ hai mở mẫu đồ họa dựng sẵn. Dòng cuối chuyển sang chương 1 bộ 114. Mỗi lệnh preview chỉ chuẩn bị tài nguyên và chọn dữ liệu cho Studio. Để xem thử một job khác, dùng đường dẫn JSON như `./preview.sh DATA/99_thu_nghiem/00_mau/studio-modes.json`.

Bản thử cũ có output và asset thật trong 99_thu_nghiem, đường dẫn cũ trong 02 là liên kết tương thích. Không di chuyển riêng các thư mục này. Muốn gom thêm một job thử đã done, dùng `./data.sh --trial ID` với đúng ID thử. Không dùng lệnh này cho bộ chính. Khi sao lưu, giữ cả thư mục youtube vì các liên kết tương đối cần tệp nguồn.
