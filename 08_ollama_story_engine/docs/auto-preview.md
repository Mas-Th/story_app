# Từ bộ truyện đến Studio

Ví dụ trên máy có bộ 115 và biên nhận viết truyện cục bộ. Từ thư mục youtube, chạy `./auto.sh 115` cho cả bộ hoặc `./auto.sh 115 --until 2` cho hai chương đầu. Lệnh chạy ngay một lượt. Mở [chương 1](http://127.0.0.1:3000/Bo-115-AI-01), chọn các mục Bo-115-AI trong Compositions. Mục Bo-115-Chuong dùng bản duyệt gốc. Nếu Studio tắt, vào 02_frontend_remotion chạy `npm run dev -- --no-open --ipv4`. Với phim có job.json riêng như 116, lệnh auto mở luồng preview sẵn có.

## Cách chạy

1. Tạo bộ mới bằng story.sh init theo hướng dẫn 08, dùng số trống từ 111. Cần Ollama ở 127.0.0.1:11434 và model trong series.json. Hệ thống đọc status rồi kiểm tra lại biên nhận trước khi dùng bản chốt.
2. Nếu đã có approved, lấy đúng các job đã duyệt. Nếu chưa, dùng story.sh write khi thiếu chương rồi kiểm tra bằng check. Bản working chỉ dùng cho preview. Không tự duyệt, nạp hàng đợi, chạy n8n hoặc xuất MP4.
3. Với arc.json, ưu tiên editor.json. Khi thiếu quyết định, chế độ --auto-editor cho Qwen tối đa hai lượt sửa theo nhịp đã có. Xem candidate-1.json, candidate-2.json nếu có và auto-editor.json. Khi không đạt, đọc handoff.json, biên tập editor.json rồi chạy lại. Nếu chưa có nhịp tiếp theo, bổ sung qua prepare và extend. Không sửa chương đã ghi sổ.
4. Đạo diễn dùng Qwen chọn camera và nền đồ họa theo nhóm tối đa sáu cảnh. Ảnh có sẵn được giữ. Hình nền biển và núi là minh họa tạm cho cảnh thiếu ảnh. Không có bước tự sinh tranh nhân vật. Có thể dùng Plan v2 riêng trong 10_preview_ai với tên ID_CHƯƠNG.plan.json để thay lựa chọn máy.
5. Codex trong phiên làm việc có thể soát và bổ sung DATA/02_shared_assets/edits/ID_CHƯƠNG.json. source_sha là SHA-256 của job đầu vào. Cảnh có thể ghi đè camera, heading và graphic (radio, notebook, map hoặc none). Các lớp graphic áp dụng cho Studio. Lệnh local không tự gọi Codex từ xa.
6. Xem DATA/01_bo/TÊN_BỘ/10_preview_ai. status.json ghi tài nguyên và bước cuối, manifest.json lưu lựa chọn gốc, chỉ dẫn đã sửa và mã nguồn. shots-*.json là phản hồi Qwen. auto-*.json là job dẫn xuất. Chạy lại cùng lệnh để dùng lại dữ liệu phù hợp. Chỉ sau khi chuẩn bị đủ chương, hệ thống mới đồng bộ danh mục Studio. ready báo dữ liệu đã sẵn sàng, không kiểm tra phát trong trình duyệt.

Hệ thống dùng khóa riêng cho lượt auto, khóa model của 08 và khóa sản xuất của 07. Một chương chuẩn bị TTS trong khi chương kế tiếp được lên kế hoạch nếu máy có ít nhất 8 luồng và 15 GiB RAM khả dụng tại điểm quyết định. Số luồng Ollama mặc định theo số lõi vật lý. Giới hạn tải bằng `YT_OLLAMA_THREADS=6 YT_TTS_SERVERS=1 ./auto.sh 115`. Đây là ngân sách lập lịch, không phải hạn mức phần cứng.


## Chữ trên đạo cụ trong Studio

Tạo `graphic-labels.json` trong thư mục bộ nếu cần ghi chữ trên đạo cụ. Chạy `./data.sh` sau khi đổi nhãn. Ví dụ `{"map":["Bến sông"],"token":["Số 01","Bến sông"]}`. Các loại map và notebook dùng dòng đầu, token và verdict dùng tối đa hai dòng. Mỗi dòng có từ 1 đến 42 ký tự. Nhãn chỉ dùng cho bản xem của bộ tương ứng và không nằm trong mã dựng chung.
