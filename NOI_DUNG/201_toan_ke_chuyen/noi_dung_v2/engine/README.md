# Chạy bộ máy tạo nội dung

Từ thư mục gốc repository, dùng môi trường Python của backend. Cần jsonschema và các dependency hiện có của contracts_v1.

```bash
PY=01_backend_tts/.venv/bin/python
ENGINE=NOI_DUNG/201_toan_ke_chuyen/noi_dung_v2/engine/batch_runner.py
$PY -m pip install jsonschema
$PY "$ENGINE" --all
$PY "$ENGINE" --validate
$PY "$ENGINE" --preview
$PY "$ENGINE" --export
```

--grade 5 giới hạn một lớp. --preview tạo job thử nghiệm trong preview_jobs; không đưa vào queue hoặc render trước khi Codex bổ sung renderer. --export chỉ xuất bài đã duyệt toán, chương trình và hình, trả mã 2 nếu còn bài chưa duyệt. Không tự đánh dấu approved.

Kịch bản sinh tự động là bản nháp 5 cảnh. Câu hỏi và lời giải còn chung chung, điều kiện áp dụng cần bổ sung, hình chỉ là brief văn bản. JSON Schema không kiểm chứng tính đúng toán học. Chưa có bộ kiểm tra SymPy, chưa có kiểm tra chương trình học tự động. Không tuyên bố nội dung sẵn sàng xuất bản. Không thay đổi 12 bài cũ. Chưa chạy kiểm thử local.
