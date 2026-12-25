# application

Mỗi file là một việc người dùng hoặc ứng dụng cần làm (use case). Use case chỉ nói chuyện với bên ngoài qua các giao diện trong `ports.py`; ai cài đặt chúng là chuyện của `packages/adapters`.

| File | Việc |
| --- | --- |
| `ports.py` | Những gì use case cần từ bên ngoài: đọc audio, chạy model, lưu trữ, xuất file, tải model. Kèm các lỗi có tên, và `KeepAwake` để máy không ngủ giữa chừng |
| `submit_file.py` | Nhận một file. Nhiều file là gọi nhiều lần, nên một file hỏng không ảnh hưởng file khác |
| `transcribe_queue.py` | Làm lần lượt từng file, lưu lại sau mỗi đoạn, đo tốc độ máy. Vì sao không song song: [ADR 0004](../../../../docs/adr/0004-hang-doi-tuan-tu.md) |
| `manage_jobs.py` | Xem danh sách, đọc văn bản, thử lại, bỏ file |
| `export_transcripts.py` | Xuất một file hoặc tất cả file đã xong |
| `prepare_model.py` | Đưa model về máy ở lần mở đầu và báo tiến độ |

Ai quen NestJS có thể hình dung: use case giống `service`, `ports.py` giống các `interface` được tiêm vào, và nơi tiêm là [`services.py`](../../../../apps/server/bocbang_server/services.py) thay cho `module`.
