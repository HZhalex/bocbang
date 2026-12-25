# speech

| File | Nội dung |
| --- | --- |
| `transcribe_cpp_engine.py` | Chạy model bằng CPU, trả về văn bản kèm mốc thời gian từng từ |

Điều cần biết khi sửa:

- Model được nạp khi có file đầu tiên, để cửa sổ mở ngay.
- Số luồng là số nhân thật. Dùng cả siêu luồng làm máy chậm hẳn, số đo ở [ADR 0004](../../../../docs/adr/0004-hang-doi-tuan-tu.md).
- Lớp này không an toàn khi gọi từ nhiều luồng. Chỉ luồng hàng đợi được dùng nó.
