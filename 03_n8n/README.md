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

Mã thoát 0 và dòng cuối stdout là đường dẫn MP4. Khi lỗi, xem output/<job>/state.json ở 02. Chỉ một pipeline chạy mỗi lúc. Không bật tự thử lại trong n8n vì 01 và 07 đã xử lý lỗi tạm thời.

Mẫu [Nguyệt Lâu](workflows/nguyet-lau.json) dùng cùng quy trình lưu phiên bản. Chạy thủ công sau khi import nếu cần. Cả hai mẫu trả đường dẫn final.mp4 ở dòng cuối khi thành công. Đọc current.json cùng thư mục để lấy version và sha256. Nếu cần giữ tham chiếu lâu dài, dùng versions/<version>.mp4. Mã thoát 130 là người dùng ngắt, không chuyển sang bước xử lý tiếp. Không cần thay đổi workflow nào đã gọi đúng lệnh CLI chung.
