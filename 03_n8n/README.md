# 03 — n8n automation

This project uses the globally installed n8n CLI. Start it from a terminal:

```bash
cd ~/youtube/03_n8n
bash run-local.sh
```

Open <http://127.0.0.1:5678>. If that port is already in use, run it on 5679:

```bash
N8N_PORT=5680 bash run-local.sh
```

The launcher binds n8n to loopback, stores its database and encryption settings
under `03_n8n/data/.n8n`, and allows file nodes to read and write only under the
`youtube/` directory. It also blocks workflows from reading n8n's own settings
files. Keep `data/` private; it contains workflow credentials and instance data.

For a workflow to be callable by an AI client through n8n's MCP support, enable
MCP access in n8n and explicitly expose only the workflows intended for that
client. The n8n MCP URL is local to this computer; a remote ChatGPT client cannot
reach `127.0.0.1` directly. Connecting it from ChatGPT requires a supported MCP
connection and a reachable HTTPS endpoint. Do not expose the editor or MCP port
to the public internet without authentication and an HTTPS reverse proxy.

Export workflows intended for source control to `workflows/` after reviewing
them for credentials or personal data.

The local task broker uses 127.0.0.1:5679. SQLite uses two read connections.
Node access to environment variables and bare Git repositories is disabled by default.

## Dựng video local

Mẫu [local-render.json](workflows/local-render.json) chạy thủ công. Import từ file vào phiên n8n local nếu cần. Không ghi đè WF1_Write hoặc WF2_Image. Node Execute Command gọi đúng một lệnh cố định trên máy đã cài dự án. Nếu node này bị tắt, dùng CLI ở README gốc. Không ghép dữ liệu từ webhook, tiêu đề hay lời thoại vào lệnh shell. Khi đổi job, sửa đường dẫn cố định sau khi kiểm tra file.

Mã thoát 0 và dòng cuối stdout là đường dẫn MP4. Khi lỗi, xem output/<nhóm>/<job>/state.json ở 02. Chỉ một pipeline chạy mỗi lúc. Không bật tự thử lại trong n8n vì 01 và 07 đã xử lý lỗi tạm thời.

Mẫu [Nguyệt Lâu](workflows/nguyet-lau.json) dùng cùng quy trình lưu phiên bản. Chạy thủ công sau khi import nếu cần. Cả hai mẫu trả đường dẫn final.mp4 ở dòng cuối khi thành công. Đọc current.json cùng thư mục để lấy version và sha256. Nếu cần giữ tham chiếu lâu dài, dùng versions/<version>.mp4. Mã thoát 130 là người dùng ngắt, không chuyển sang bước xử lý tiếp. Không cần thay đổi workflow nào đã gọi đúng lệnh CLI chung.

## Hai workflow chính

[WF1_Write](http://127.0.0.1:5678/workflow/MmWd2kfmouUJt0vh) có 8 node. [WF2_Image](http://127.0.0.1:5678/workflow/qnNvJD8PRIstvEyl) có 3 node và chỉ nhận lô từ WF1. Nguồn triển khai là [production.json](workflows/production.json). Hai mẫu cũ phía trên chỉ dùng để kiểm tra tương thích. Không cần nhập lại production.json trên máy đang sử dụng. File chứa ID cố định nên việc nhập có thể thay thế workflow trùng ID.

```mermaid
flowchart LR
 A[WF1 • Thủ công] --> B[Nhận lô SQLite]
 B --> C[Kiểm tra kịch bản]
 C --> D[WF2 • Kiểm nguồn và lập brief]
 D --> E[WF2 • Chuẩn hóa hình]
 E --> F[WF1 • Giọng và timeline]
 F --> G[Phân loại cache]
 G --> H[Dựng hoặc dùng lại]
 H --> I[Kiểm tra phiên bản]
```

Mỗi node Execute Command gọi script cố định `03_n8n/worker.sh`. Chỉ mã lô dạng hex đi qua biểu thức. Nguồn kịch bản nằm ở máy local. Không ghép nội dung vào shell. Mỗi bước chỉ nhận đúng lô và đúng thứ tự. Lỗi riêng từng video ghi vào SQLite. Nếu cuối lô có video lỗi, workflow báo lỗi dù những video khác đã hoàn thành. Kiểm tra queue.sh status trước khi thử lại.

Bấm Execute workflow tại WF1_Write. Nếu đã thêm job vào hàng chờ, WF1 lấy toàn bộ job đang chờ ở thời điểm bắt đầu. Nếu trống và không còn lô đang thực hiện, nó đọc active-job.json với đường dẫn tương đối từ gốc dự án. Dùng file TXT hoặc JSON. WF1 kiểm tra nội dung được cung cấp, không tự sáng tác truyện. WF2 chuẩn bị ảnh có sẵn, không gọi dịch vụ tạo ảnh trên mạng. Không có lịch, webhook hay lệnh tự đăng video.

### Khi WF1 hoặc WF2 không nhận được phản hồi

Dùng `./queue.sh status` và `./queue.sh inspect MA_LO` từ gốc dự án. `./queue.sh resume MA_LO` tiếp tục đúng lô sau khi kiểm tra nguyên nhân. Bước đã xác nhận có thể gọi lại với cùng mã lô. Nếu không có job mới và chỉ một lô chưa đi hết các bước, start nhận lại mã đó trước khi dùng active-job.json. Nếu có nhiều lô dở dang, chọn mã cụ thể. Khi đã đi hết các bước nhưng còn waiting hoặc failed, xem trạng thái từng chương và hướng dẫn trong 07. Không dùng start để lấy lại kết quả của một lô đã kết thúc.

### Đầu vào truyện Ollama

08 tạo nội dung trước khi WF1 nhận việc. Dùng `./story.sh check TEN_BO` và khi muốn sản xuất, `./story.sh enqueue TEN_BO` từ gốc youtube. WF1 và WF2 dùng hàng đợi chung. Không cần đổi active-job.json. Không có lịch tự sinh truyện.
