# YouTube local · Từ lời dẫn đến MP4

Chạy tại `~/youtube`. Một job JSON mô tả các cảnh theo thứ tự. Lệnh dưới đây dùng lại server TTS hiện có hoặc mở một API tạm khi cần âm thanh mới. Không cần mở Studio hoặc n8n để xuất video.

```bash
cd ~/youtube
./produce.sh 07_tai_lieu_va_quy_trinh_agent/examples/demo.json
```

Kết quả mẫu nằm trong `02_frontend_remotion/output/mien-suong/`. Chỉ dùng `final.mp4` khi `state.json` ghi `done` cho đúng phiên bản job. Thêm `--prepare-only` để dừng sau khi chuẩn bị ảnh, giọng và timeline.

```mermaid
flowchart TD
    A[Job v1 từ CLI hoặc n8n] --> B[07 Kiểm tra và khóa]
    B --> C[04 Brief và ảnh nguồn]
    C --> D[05 Kiểm tra và chuẩn hóa ảnh]
    D --> E[01 Giọng đọc tuần tự]
    E --> F[07 Timeline v1]
    G[06 Chuyển động] --> F
    F --> H[02 Remotion 2D hoặc Three.js]
    H --> I[ffprobe xác nhận MP4]
    I --> J[final.mp4]
    B -.-> K[state.json]
    D -.-> K
    E -.-> K
    I -.-> K
    K -. chạy lại cùng job .-> B
```

| Thành phần | Trách nhiệm |
|---|---|
| [01 Backend](01_backend_tts/README.md) | API, hàng đợi, giọng và lỗi |
| [02 Remotion](02_frontend_remotion/README.md) | 10 mô-đun dựng phim, 2D và 3D |
| [03 n8n](03_n8n/README.md) | Workflow mẫu chạy cùng CLI |
| [04 Tài nguyên](04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/README.md) | Nhận ảnh, tạo ảnh nền, lập brief |
| [05 Chuyển đổi](05_chuyen_doi_hinh_anh_va_kiem_tra/README.md) | Chuẩn hóa, kiểm tra ảnh |
| [06 Chuyển động](06_thu_vien_chuyen_dong/README.md) | Preset camera |
| [07 Điều phối](07_tai_lieu_va_quy_trinh_agent/README.md) | Hợp đồng, khôi phục, bàn giao |
| [AGENTS.md](AGENTS.md) | Điểm bắt đầu cho agent |

## Vận hành

- `./verify.sh` kiểm tra thư viện, API giả lập, phục hồi, schema, ESLint và TypeScript. `./verify.sh --render` chạy thêm job mẫu, có sử dụng cache.
- `./start-all.sh` mở [TTS](http://127.0.0.1:8000/docs), [Studio](http://127.0.0.1:3000) và [n8n](http://127.0.0.1:5678). Dừng bằng Ctrl+C ở terminal đó. Không khởi động thêm khi CLI đang dùng API tạm. Kiểm tra log riêng trong `logs/` nếu dịch vụ dừng.
- Cài mới trên Linux với Python 3.12, Node 22.13+, npm, ffmpeg và ffprobe. Tạo venv bằng `python3 -m venv 01_backend_tts/.venv` rồi chạy `01_backend_tts/.venv/bin/python -m pip install -r 01_backend_tts/requirements.txt`. Trong 02 chạy `npm ci` và `npx remotion browser ensure`. n8n CLI chỉ cần khi dùng 03 hoặc chạy cả nhóm. Lần đầu cần mạng để tải trình duyệt và model.
- Chỉ lưu mã, hợp đồng và mẫu không chứa bí mật vào Git. Dữ liệu n8n, WAV, ảnh nguồn, timeline và output cần được sao lưu riêng theo nhu cầu.

## Quản lý bản dựng

```bash
bash 12_nguyet_lau/build.sh
./versions.sh nguyet-lau
./versions.sh nguyet-lau --restore v001
```

Lệnh đầu dựng hoặc dùng lại bản trùng nội dung. Lệnh thứ hai liệt kê phiên bản và kiểm tra SHA-256. Lệnh cuối chủ động đổi final.mp4 sang bản đã chọn. Dùng id khác thay cho nguyet-lau với dự án khác. [Chi tiết và phục hồi](07_tai_lieu_va_quy_trinh_agent/README.md#phiên-bản).

Mỗi video nằm trong `02_frontend_remotion/output/<id>/`. Video hiện hành là final.mp4. Lịch sử ở versions/, nhật ký ở logs/. Không có tác vụ tự xóa phiên bản. Các bản này nằm cùng ổ đĩa, hãy sao lưu riêng khi cần giữ lâu dài.

Trên Linux Mint mở System Monitor bằng `gnome-system-monitor`. Dùng `top` để xem tiến trình và `df -h .` để xem dung lượng trống. Khi dựng phim, tiến độ xuất hiện tại terminal.

## Sản xuất nhiều video trên máy

```bash
cd ~/youtube
./queue.sh add 07_tai_lieu_va_quy_trinh_agent/examples/demo.json 12_nguyet_lau/job.json
./queue.sh status
```

Để n8n điều phối, chạy `./start-all.sh` khi ba dịch vụ đang tắt, mở [WF1_Write](http://127.0.0.1:5678/workflow/MmWd2kfmouUJt0vh) và nhấn Execute workflow. WF1 gọi WF2_Image. Khi hàng chờ trống, nút này dùng job mặc định trong 03_n8n/active-job.json. Cả hai workflow đều ở chế độ thủ công.

Để xử lý trực tiếp bằng cùng bộ xử lý local, chạy `./queue.sh run` thay cho nút trong n8n. Không cần mở Codex. Lệnh run chỉ lấy các job đang chờ. [Hướng dẫn hàng đợi](07_tai_lieu_va_quy_trinh_agent/README.md#hàng-đợi-local).

## Viết truyện local

Dùng [08 · Ollama Story Engine](08_ollama_story_engine/README.md) để tạo đề cương, chương truyện và job video. Giữ nội dung riêng ở thư mục 11 trở đi. Bộ thử 14_chuyen_do_luc_ba_gio có bản thảo và phản biện thực tế. Lệnh `./story.sh check 14_chuyen_do_luc_ba_gio` kiểm tra chuyển giao mà không khởi động render.
