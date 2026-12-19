# 08 · Viết truyện với Ollama local

Nguồn mỗi bộ nằm trong `NOI_DUNG/<tên_bộ>/`. Lệnh `./story.sh` vẫn nhận tên bộ ngắn. Khi dùng `init --use-empty`, đặt thư mục trống trong `NOI_DUNG/`. Bản xem và biên nhận của từng chương nằm trong `DATA/01_bo/<tên_bộ>/10_preview_ai/`.

[Tự động viết, kiểm tra và làm bản xem](docs/auto-preview.md) bằng `./auto.sh SỐ_BỘ`.

Mọi lệnh chạy từ thư mục youtube. Hệ thống chỉ gọi Ollama tại 127.0.0.1:11434. Mã nguồn, schema và khóa điều phối nằm trong 08. Mỗi bộ truyện có thư mục riêng từ 111 trở lên. Bộ mẫu ở 114_chuyen_do_luc_ba_gio.

## Tạo bộ mới

```bash
./story.sh init 117_nha_ga --title 'Nhà ga bên hồ' --idea 'Người gác ga nhận bức thư đề ngày mai.' --chapters 2 --words 180
./story.sh plan 117_nha_ga
./story.sh write 117_nha_ga --until 1
./story.sh status 117_nha_ga
./story.sh write 117_nha_ga
./story.sh check 117_nha_ga
```

Có thể bỏ qua plan và chạy write trực tiếp. Tùy chọn init gồm --model, --style và các cờ trong ví dụ. Mỗi thư mục dùng số riêng. Chỉ dùng chữ thường không dấu, số, gạch nối và gạch dưới. Độ dài mục tiêu từ 80 đến 400 từ mỗi chương. Ưu tiên chạy thử một chương trước. --until là số chương cuối tính từ đầu bộ.

## Từ bản thảo tới video

Đọc story.md và soát từng draft.json, review.json, final.json. Để sửa văn bản sau khi chốt, đặt proposed.json theo mẫu final.json ở thư mục chương. Dùng `./story.sh approve 117_nha_ga` sau khi đọc và biên tập toàn bộ. Lệnh này tạo approved/story.md và approved/jobs riêng, không sửa bản máy. Khi muốn sản xuất, dùng `./story.sh enqueue 117_nha_ga` để kiểm bản chốt và thêm jobs sang 07. Dùng WF1_Write hoặc `./queue.sh run` để nhận lô. WF1 gọi WF2_Image. Không chạy đồng thời hai bộ điều phối cho cùng lô. Lệnh enqueue gửi từ chương đầu tới mốc --until hoặc hết bộ. Hàng đợi chỉ bỏ trùng job đang chờ hay chạy. Lệnh check không thêm việc.

Mỗi cảnh có lời đọc và brief tiếng Việt. Khi image trống, 02 dùng nền mặc định. 08 không tự vẽ tranh. Để dùng ảnh riêng, sao chép job đã chốt sang thư mục sản xuất riêng của bộ, đổi id, điền image từ inbox 04, thêm bằng `./queue.sh add`. Không sửa trực tiếp file jobs do 08 quản lý.

## Quy trình và tiếp quản

Xem [kiến trúc và xử lý sự cố](docs/architecture.md). Chạy `./story.sh schema` sau khi sửa hợp đồng, chạy `./verify.sh` để kiểm thử. Không đưa cơ sở dữ liệu, model và tệp khóa vào Git.

### Truyện có phân vai

Dùng `init --use-empty` khi đã có đúng một thư mục thật rỗng cùng tên. Tùy chọn này vẫn từ chối thư mục chứa tệp và liên kết tượng trưng.

Với bộ có `voices.json`, mỗi dòng thoại bắt đầu bằng — và đứng riêng. Chỉ định vai theo thứ tự trong dialogue với khóa số chương viết dưới dạng chuỗi, không thêm số 0. Các dòng khác dùng vai kể. Bản cuốn chiếu chờ editor.json kể cả khi bật auto-editor. Soát giọng và lời trước khi chốt. Sai số lượt, tên vai hoặc tốc độ chặn ghi sổ. File này được giữ cùng bản duyệt. Dùng story.sh write theo từng chương rồi auto.sh với cùng mốc --until. Không đổi vai đã xuất job.
