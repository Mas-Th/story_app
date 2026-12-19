# 06 · Preset camera

[presets.json](presets.json) là nguồn tham số duy nhất cho job. Dùng tên preset tại trường motion. Nếu bỏ qua sẽ dùng push.

| Tên | Hành vi |
|---|---|
| still | Giữ camera, vật thể 3D vẫn có thể quay |
| ease-in, closer | Tiến nhẹ từ 100% đến 104,5% rồi 109% qua hai câu cùng tranh |
| wider, ease-out | Lùi nhẹ từ 109% đến 104,5% rồi 100% qua hai câu cùng tranh |
| push, pull | Phóng gần, thu xa |
| left, right | Dịch ảnh sang trái hoặc phải |

Để mở rộng, thêm tên và ba số from, to, pan. Hai mức zoom trong khoảng 1–2. Pan là phần trăm chiều ngang ở mỗi đầu hành trình, tối đa 25 theo trị tuyệt đối. Cần thỏa `2 × abs(pan) ≤ 100 × (min(from,to) − 1)` để không lộ viền.

07 xác nhận tham số và chép giá trị vào timeline. 02 tính easing và phép biến đổi theo frame. Thay preset chỉ cần dựng lại hình, WAV được dùng lại.
