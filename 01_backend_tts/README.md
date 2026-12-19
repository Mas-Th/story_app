# 01 · API giọng nói

Tìm WAV theo giọng và câu thoại trong [00_TRA_CUU](00_TRA_CUU/00_TIM_KIEM.html). Chọn bộ và lọc **Giọng đọc**. Thư mục `outputs` là bộ nhớ đệm của dịch vụ.

Chạy từ đây bằng `./run-local.sh`. Dùng một worker trên CPU. [OpenAPI](http://127.0.0.1:8000/docs) là hợp đồng HTTP trực tiếp. Cài đặt và dựng video theo [README gốc](../README.md).

```mermaid
flowchart LR
  C[CLI / n8n / Studio] --> M[Request ID và giới hạn body]
  M --> V[Pydantic]
  V --> Q[Scheduler FIFO]
  Q --> T[TtsEngine]
  T --> P[VieNeu ONNX]
  P --> W[Kiểm tra WAV và đổi tên]
  W --> R[FileResponse]
  V --> E[Problem JSON]
  Q --> E
  P --> E
```

| Đường dẫn dưới /api/v1 | Dữ liệu thành công |
|---|---|
| GET /health | Trạng thái tokenizer, model_loaded, pending gồm cả tác vụ đang chạy, capacity |
| GET /tts/voices | engine và danh sách voices gồm voice_id, label |
| POST /tts/generate | audio/wav 48 kHz và X-TTS-Audio-Id, X-TTS-Engine, X-TTS-Voice mã hóa URL, X-TTS-Sample-Rate |

```bash
curl --fail-with-body http://127.0.0.1:8000/api/v1/tts/generate \
  -H 'Content-Type: application/json' \
  -d '{"text":"Chào buổi sáng.","voice_id":"Anh Khôi"}' -o /tmp/loi-dan.wav
```

Gửi 1–10.000 ký tự, có nội dung, không thêm trường lạ. Bỏ voice_id để dùng mặc định. Mọi phản hồi API có X-Request-ID. Một lỗi điển hình có dạng

```json
{"request_id":"abc123","detail":"Hệ thống đang bận.","error":{"code":"queue_full","retryable":true,"retry_after_seconds":2,"fields":[]}}
```

| HTTP | Cách xử lý |
|---|---|
| 411, 413 | Gửi JSON có Content-Length tối đa 128 KiB, không dùng chunked |
| 422 | Sửa trường ở fields hoặc chọn lại voice_id |
| 429 | queue_full, queue_timeout hoặc rate_limit. Chờ Retry-After |
| 503 | SDK đã thử 3 lần. Xem log theo request_id rồi chạy lại khi đã xử lý |
| 500 | Kiểm tra quyền ghi, dung lượng và traceback. Không thử liên tục |

## Phân trách nhiệm

- `app/api` xử lý HTTP. `schemas` định nghĩa dữ liệu. `services/contracts.py` mô tả TtsEngine. Thay nhà cung cấp ở `dependencies.py`.
- `services/scheduler.py` cho phép 30 lượt được nhận trong cửa sổ 60 giây, chung cho voices và generate. Tối đa 1 chạy và 4 chờ, hết hạn đợi khóa sau 120 giây. Nghỉ tối thiểu 350 ms giữa các tác vụ. TTSUnavailableError thử thêm hai lần sau 1 và 2 giây. Sai giọng bị từ chối ngay.
- Hàng đợi nằm trong RAM. Không chạy nhiều worker. Thời gian chờ hàng đợi không giới hạn thời gian suy luận của SDK. Khi tắt server, phục hồi qua checkpoint ở 07.
- `providers/vieneu.py` lưu WAV theo SHA-256 của engine, phiên bản SDK, giọng và lời. Khi thay model, cập nhật khóa cache ở adapter và pipeline. Chỉ xuất file sau khi WAV hợp lệ. File cũ trong outputs không tự xóa.
- Tải model lần đầu cần mạng. Sau khi đã tải đủ, có thể dùng `HF_HUB_OFFLINE=1`. model_loaded=false lúc khởi động là bình thường. Để kiểm tra suy luận thực, chạy `.venv/bin/python smoke_test.py` khi API đang hoạt động.
