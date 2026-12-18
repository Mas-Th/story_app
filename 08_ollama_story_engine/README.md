# 08 · Viết truyện với Ollama local

Mọi lệnh chạy từ thư mục youtube. Hệ thống chỉ gọi Ollama tại 127.0.0.1:11434. Mã nguồn, schema và khóa điều phối nằm trong 08. Mỗi bộ truyện có thư mục riêng từ 11 trở lên. Bộ mẫu ở 14_chuyen_do_luc_ba_gio.

## Tạo bộ mới

```bash
./story.sh init 15_nha_ga --title 'Nhà ga bên hồ' --idea 'Người gác ga nhận bức thư đề ngày mai.' --chapters 2 --words 180
./story.sh plan 15_nha_ga
./story.sh write 15_nha_ga --until 1
./story.sh status 15_nha_ga
./story.sh write 15_nha_ga
./story.sh check 15_nha_ga
```

Có thể bỏ qua plan và chạy write trực tiếp. Tùy chọn init gồm --model, --style và các cờ trong ví dụ. Mỗi thư mục dùng số riêng. Chỉ dùng chữ thường không dấu, số, gạch nối và gạch dưới. Độ dài mục tiêu từ 80 đến 400 từ mỗi chương. Ưu tiên chạy thử một chương trước. --until là số chương cuối tính từ đầu bộ.

## Từ bản thảo tới video

Đọc story.md và soát từng draft.json, review.json, final.json. Để sửa văn bản sau khi chốt, đặt proposed.json theo mẫu final.json ở thư mục chương. Dùng `./story.sh approve 15_nha_ga` sau khi đọc và biên tập toàn bộ. Lệnh này tạo approved/story.md và approved/jobs riêng, không sửa bản máy. Khi muốn sản xuất, dùng `./story.sh enqueue 15_nha_ga` để kiểm bản chốt và thêm jobs sang 07. Dùng WF1_Write hoặc `./queue.sh run` để nhận lô. WF1 gọi WF2_Image. Không chạy đồng thời hai bộ điều phối cho cùng lô. Lệnh enqueue gửi từ chương đầu tới mốc --until hoặc hết bộ. Hàng đợi chỉ bỏ trùng job đang chờ hay chạy. Lệnh check không thêm việc.

Mỗi cảnh có lời đọc và brief tiếng Việt. Khi image trống, 02 dùng nền mặc định. 08 không tự vẽ tranh. Để dùng ảnh riêng, sao chép job đã chốt sang thư mục sản xuất riêng của bộ, đổi id, điền image từ inbox 04, thêm bằng `./queue.sh add`. Không sửa trực tiếp file jobs do 08 quản lý.

## Quy trình và tiếp quản

Xem [kiến trúc và xử lý sự cố](docs/architecture.md). Chạy `./story.sh schema` sau khi sửa hợp đồng, chạy `./verify.sh` để kiểm thử. Không đưa cơ sở dữ liệu, model và tệp khóa vào Git.
