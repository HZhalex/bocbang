# domain

Khái niệm và luật, toàn dữ liệu bất biến và hàm thuần. Cùng đầu vào luôn cho cùng kết quả.

| File | Nội dung |
| --- | --- |
| `job.py` | Một file audio trên đường thành văn bản: chờ, đang chạy, xong, hỏng. Bước nhảy sai trạng thái sẽ báo lỗi. Chỉ lỗi của bộ nhận giọng nói mới được thử lại, vì file hỏng thì chạy lại vẫn hỏng |
| `transcript.py` | Văn bản cùng mốc thời gian từng từ. Nếu model thiếu mốc của vài từ thì ước lượng theo độ dài, không bao giờ bỏ mất chữ |
| `layout.py` | Chia văn bản thành đoạn để đọc và thành phụ đề (42 ký tự mỗi dòng, 2 dòng, tối đa 7 giây, theo hướng dẫn của Netflix) |
| `file_names.py` | Làm sạch tên file người dùng đưa vào, và đánh số khi trùng tên |

Thêm luật mới thì viết ở đây trước, kèm test trong `packages/core/tests/test_domain.py`.
