# YouTube local · Từ lời dẫn đến MP4

**Thư mục gốc** · [Bộ truyện và phim](NOI_DUNG/) · [Kết quả](02_frontend_remotion/output/) · [Ảnh và tiếng theo cảnh](02_frontend_remotion/public/asset/) · [Công cụ 09–16](CONG_CU/) · [Cách tìm tệp](PROJECT_MAP.md)

**Tìm tệp trên máy** · [Tra cứu theo bộ, tập, chương và loại tệp](00_TRA_CUU/00_TIM_KIEM.html) · [Mở thư mục](00_TRA_CUU/01_theo_bo/) · [Hướng dẫn](DATA/README.md). Chạy `./data.sh` để tạo hoặc cập nhật danh mục.

Chạy `./local.sh` để xem công việc đang dở. [Bản đồ tiếp quản và lệnh local](PROJECT_MAP.md).

[Chạy tự động tới Studio](08_ollama_story_engine/docs/auto-preview.md) · [Mẫu 2D và 2.5D](DATA/99_thu_nghiem/00_mau/studio-modes.json)

[Mở kho DATA theo bộ và bản thử](DATA/README.md) · [Đang xem](DATA/00_dang_xem/) · [Studio](http://127.0.0.1:3000/MyComp)

Để xem trực tiếp, chạy `./preview.sh DATA/99_thu_nghiem/00_mau/studio-modes.json` rồi mở [Studio MyComp](http://127.0.0.1:3000/MyComp). [Hướng dẫn preview](02_frontend_remotion/README.md).

## Quy trình hình ảnh

Quy trình chính không cài đặt, khởi động hay gọi ComfyUI. Dùng tranh đã duyệt trong [inbox của 04](04_kiem_soat_tai_nguyen_va_xay_dung_hinh_anh/README.md) hoặc đồ họa dựng sẵn trong Remotion. Khi cần tranh nhân vật mới, tạo và duyệt tranh riêng trước khi gắn tên tệp vào job. Nếu job khai báo tệp thiếu, bước kiểm tra sẽ dừng để bổ sung đúng ảnh.

Chạy `./verify.sh --render` để kiểm tra và xuất MP4 mẫu. Lệnh `./auto.sh` và `./preview.sh` chỉ chuẩn bị bản xem. Sau khi duyệt, dùng `./produce.sh <job.json>` để kết xuất. Việc đăng YouTube vẫn làm riêng.

Chạy tại `~/youtube`. Một job JSON mô tả các cảnh theo thứ tự. Lệnh dưới đây dùng lại server TTS hiện có hoặc mở một API tạm khi cần âm thanh mới. Không cần mở Studio hoặc n8n để xuất video.

```bash
cd ~/youtube
./produce.sh 07_tai_lieu_va_quy_trinh_agent/examples/demo.json
```

Kết quả mẫu nằm trong `DATA/99_thu_nghiem/mien-suong/output/`. Chỉ dùng `final.mp4` khi `state.json` ghi `done` cho đúng phiên bản job. Thêm `--prepare-only` để dừng sau khi chuẩn bị ảnh, giọng và timeline.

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

## Nội dung riêng trên máy

Git chỉ lưu mã, tài liệu và các mẫu đã công khai. Thư mục bộ mới có số từ ba chữ số, ghi chú biên tập, danh mục Studio, ảnh, giọng và kết quả dựng được bỏ qua. Tệp mẫu đã được Git theo dõi vẫn có thể thay đổi. Tạo bộ riêng để viết truyện mới và sao lưu dữ liệu cục bộ riêng.

## Quản lý bản dựng

```bash
bash NOI_DUNG/112_nguyet_lau/build.sh
./versions.sh nguyet-lau
./versions.sh nguyet-lau --restore v001
```

Lệnh đầu dựng hoặc dùng lại bản trùng nội dung. Lệnh thứ hai liệt kê phiên bản và kiểm tra SHA-256. Lệnh cuối chủ động đổi final.mp4 sang bản đã chọn. Dùng id khác thay cho nguyet-lau với dự án khác. [Chi tiết và phục hồi](07_tai_lieu_va_quy_trinh_agent/README.md#phiên-bản).

Mỗi video nằm trong `02_frontend_remotion/output/<nhóm>/<id>/`. Video hiện hành là final.mp4. Lịch sử ở versions/, nhật ký ở logs/. Không có tác vụ tự xóa phiên bản. Các bản này nằm cùng ổ đĩa, hãy sao lưu riêng khi cần giữ lâu dài.

Trên Linux Mint mở System Monitor bằng `gnome-system-monitor`. Dùng `top` để xem tiến trình và `df -h .` để xem dung lượng trống. Khi dựng phim, tiến độ xuất hiện tại terminal.

## Sản xuất nhiều video trên máy

```bash
cd ~/youtube
./queue.sh add 07_tai_lieu_va_quy_trinh_agent/examples/demo.json NOI_DUNG/112_nguyet_lau/job.json
./queue.sh status
```

Để n8n điều phối, chạy `./start-all.sh` khi ba dịch vụ đang tắt, mở [WF1_Write](http://127.0.0.1:5678/workflow/MmWd2kfmouUJt0vh) và nhấn Execute workflow. WF1 gọi WF2_Image. Khi hàng chờ trống, nút này dùng job mặc định trong 03_n8n/active-job.json. Cả hai workflow đều ở chế độ thủ công.

Để xử lý trực tiếp bằng cùng bộ xử lý local, chạy `./queue.sh run` thay cho nút trong n8n. Không cần mở Codex. Lệnh run chỉ lấy các job đang chờ. [Hướng dẫn hàng đợi](07_tai_lieu_va_quy_trinh_agent/README.md#hàng-đợi-local).

## Viết truyện local

Dùng [08 · Ollama Story Engine](08_ollama_story_engine/README.md) để tạo đề cương, chương truyện và job video. Giữ nội dung riêng ở thư mục 111 trở đi. Bộ thử 114_chuyen_do_luc_ba_gio có bản thảo và phản biện thực tế. Khi mới tải mã nguồn, có thể dùng trực tiếp job JSON trong `approved/jobs/` của bộ mẫu. Lệnh `./story.sh check` cần biên nhận trong memory.sqlite trên máy đã viết truyện.

## Làm video 2D và 2.5D

Xem [hướng dẫn đạo diễn](CONG_CU/10_director/README.md). Dùng chung kịch bản, ảnh, giọng, hàng đợi và phiên bản. Các mô-đun 09–16 nằm trong `CONG_CU/`, các bộ nội dung hiện dùng số từ 111. Mẫu dưới đây có ba cảnh và dùng đồ họa dựng sẵn.

```bash
./direct.sh DATA/99_thu_nghiem/00_mau/studio-modes.json
./produce.sh DATA/99_thu_nghiem/00_mau/studio-modes.json
01_backend_tts/.venv/bin/python CONG_CU/16_quality/review.py DATA/99_thu_nghiem/00_mau/studio-modes.json
```
