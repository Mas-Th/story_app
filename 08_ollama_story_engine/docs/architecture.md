# Kiến trúc và vận hành

```mermaid
flowchart TD
    S[11+ · series.json] --> A[02 · Prompt]
    A <--> L[01 · API Ollama local]
    L --> P[03 thế giới + 04 nhân vật + 05 đề cương]
    P --> W[06 · Viết chương]
    M[07 · SQLite theo bộ] --> W
    W --> R[08 · Phản biện]
    R --> E[09 · Biên tập]
    E --> Q[11 · Kiểm định]
    Q --> M
    Q --> C[10 · Chia cảnh]
    C --> X[12 · Xuất Job v1]
    X --> V[07 cấp dự án · queue.sh]
    V --> N[WF1 + WF2 · ảnh, TTS, Remotion]
```

Số trong sơ đồ từ 01 đến 12 là module con của 08. Thư mục gốc 07_tai_lieu_va_quy_trinh_agent sở hữu hợp đồng video. 08 dùng trực tiếp lớp Job, Scene và trình đọc intake của 07. Ollama không có quyền thực thi shell. Chỉ có lệnh enqueue gọi queue.sh với danh sách đường dẫn đã kiểm tra. Cơ sở dữ liệu và văn bản của mỗi bộ đặt riêng bên ngoài 08.

## Chu trình một chương

1. Lưu series.json trước khi gọi model. Model cần cài sẵn. API local nhận JSON có schema. Khóa chung trong database tuần tự hóa các lệnh sinh nội dung để hạn chế cạnh tranh bộ nhớ. Kiểm tra RAM trống khả dụng trước khi gửi. Sau một phút dưới 8 GiB, lưu paused. Đây là ngưỡng thăm dò, không phải giới hạn RAM cứng.
2. Đọc outline.generated.json sau lệnh plan. Nếu cần, chuẩn bị outline.json đúng schema Plan trước khi viết. Với bộ tạo bằng init, tệp hide_ending ẩn trường turning_point và ending khỏi lời nhắc viết chương mở đầu của truyện nhiều chương. Nhân vật và đề cương vẫn có thể chứa gợi ý. Ghi chú từng chương tùy chọn tại chapters/0001/direction.txt, tối đa 800 ký tự, viết trước khi sinh chương.
3. Bộ nhớ lưu các bước vào memory.sqlite, dùng WAL và synchronous FULL. Đầu vào viết gồm kế hoạch, tóm tắt và tình tiết bỏ ngỏ của chương đầu cùng hai chương gần nhất. Các chương khác vẫn lưu trên đĩa. Chưa có truy hồi ngữ nghĩa trên toàn bộ truyện dài. Thiết lập mặc định 4096 token ngữ cảnh, tối đa 1350 token sinh mỗi lần. Tránh đề cương và ghi chú dài.
4. Kiểm tra draft.json, review.json, edit.json nếu có và final.json. Qwen tự phản biện. Khi có lỗi, hệ thống thử biên tập một lượt nếu không có override.json của biên tập viên. Kiểm tra cứng gồm độ dài, chữ Hán, trùng nguyên đoạn, giới hạn TTS và cấu trúc. Không tự xác nhận tính hợp lý của mọi tình tiết. Cần đọc trước khi sản xuất.
5. Kết quả gồm story.md, metrics.json và jobs/*.json. Không tự động tạo ảnh, render hoặc công khai nội dung. Dùng check trước enqueue. Theo dõi tiếp bằng queue.sh status và queue.sh inspect.

## Sự cố

- Dùng story.sh status TEN_BO để đọc bước cuối. Nếu trạng thái running, kiểm tra tiến trình trước khi kết luận treo. Mỗi lần đọc API chờ tối đa 600 giây I/O, thử tối đa ba lần khi kết nối lỗi hoặc JSON sai. Sau khi có model và tài nguyên, chạy lại cùng lệnh write. Các bước có biên nhận khớp được tái sử dụng.
- Khóa biên nhận phụ thuộc digest model, prompt, schema và seed. SHA-256 kiểm tra dữ liệu trả về khi đọc lại. Không đổi model, đề cương hay lời nhắc giữa chừng. Nếu bị ngắt trước khi lưu biên nhận có thể phải sinh lại bước đó. Không xóa cơ sở dữ liệu để chữa lỗi. Sao lưu nguyên thư mục bộ khi không có tiến trình ghi.
- Nếu kiểm định cứng thất bại trước khi chốt, tạo override.json cùng cấu trúc với draft.json rồi chạy lại write. Không sửa tệp đang có tiến trình ghi. Khi đổi tình tiết chương đã chốt, dùng bộ mới và id mới để tránh ghép sai lịch sử. Không ghi đè job mà người dùng đã sửa.
- Các số đo eval_duration và total_duration do Ollama trả về dùng nano giây. Tốc độ sinh bằng tổng eval_count chia tổng eval_duration tính theo giây. Thời gian API bao gồm đọc prompt, nạp model và sinh. Không dùng số token để suy ra số từ.
