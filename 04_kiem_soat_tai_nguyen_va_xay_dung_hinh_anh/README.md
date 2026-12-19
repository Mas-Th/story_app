# 04 · Ảnh nguồn và tài nguyên

Đặt ảnh theo bộ trong `inbox/<tên_bộ>/`. Ảnh nhiều bộ cùng dùng để trong `inbox/00_dung_chung/`. Tên tệp phải duy nhất trong toàn inbox vì job v1 lưu tên tệp. Ảnh chưa xác định được nơi dùng ở `00_chua_phan_loai`. Mô tả từng job được ghi theo bộ trong `briefs/`.

[Tìm ảnh theo bộ](00_TRA_CUU/01_theo_bo/) · [Ảnh chưa xác định được nguồn sử dụng](00_TRA_CUU/04_chua_phan_loai/) · [Tranh dùng chung](00_TRA_CUU/02_dung_chung/). Ảnh gốc ở `01_anh_goc`, ảnh đã xử lý ở `02_anh_dung` trong từng job.

Đặt ảnh gốc ở `inbox/`, rồi ghi tên vào trường image của cảnh. Tên chỉ dùng chữ Latin không dấu, chữ số, gạch ngang hoặc gạch dưới và phần mở rộng chữ thường jpg, jpeg, png hoặc webp. Không dẫn URL hoặc đường dẫn bên ngoài inbox.

Tạo ảnh nền từ hai mẫu dựng sẵn tại thư mục gốc bằng các lệnh sau.

```bash
python3 04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/create_plate.py binh-minh --phase 0.25
python3 04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/create_plate.py quy-dao --three --phase 0.7
```

Kết quả là binh-minh.png và quy-dao.png. Phase nhận từ 0 đến 1. Chọn tên mới nếu đã có ảnh. Dùng chung Plate với 02, không cần dịch vụ tạo ảnh bên ngoài.

Trong bước chuẩn bị, resources.py kiểm tra node, ffprobe, tối thiểu 1 GiB trống và từng ảnh tối đa 32 MiB. Đây là ngưỡng đầu vào, không đảm bảo đủ chỗ cho video dài. File `briefs/<id>.json` ghi yêu cầu hình ảnh từng cảnh để người hoặc agent chuẩn bị. Brief không tự gọi mô hình tạo ảnh. Thiếu ảnh đã khai báo sẽ dừng. Khi bỏ image, hệ thống dùng cảnh núi hoặc Three.js theo trường three.
