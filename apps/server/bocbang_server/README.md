# bocbang_server

| Mục | Nội dung |
| --- | --- |
| `services.py` | Nơi duy nhất ghép use case với adapter. Muốn biết ứng dụng gồm những gì, đọc file này trước |
| `worker.py` | Hai luồng nền: một tải model, một chạy hàng đợi |
| `app.py` | Ghép API, luồng nền và các trang web thành một ứng dụng FastAPI |
| [api/](api) | Các đường dẫn HTTP và phần chặn trang web lạ |
| `__main__.py` | Lệnh chạy khi phát triển |

Lúc tắt, luồng nền có 2 giây để dừng. Việc chưa xong được `TranscribeQueue.recover` nhặt lại ở lần mở sau.
