# bocbang_desktop

| File | Nội dung |
| --- | --- |
| `__main__.py` | Điểm bắt đầu: ghi log, kiểm tra WebView2, khởi động server, mở cửa sổ. Mở lần thứ hai thì hiện lại cửa sổ đang có |
| `local_server.py` | Chạy server ở luồng nền, trên một cổng trống chỉ máy này gọi được |
| `save.py` | Nút tải về gọi thẳng vào đây để mở hộp thoại "Save as". Lý do: [ADR 0006](../../../docs/adr/0006-tu-luu-file.md) |
| `closing.py` | Hỏi lại khi đóng cửa sổ lúc còn file chưa xong |
| `windows.py` | Mọi lời gọi thẳng tới Windows: chặn hai bản chạy cùng lúc, đưa cửa sổ lên trước, báo cho bộ cài biết ứng dụng đang mở, giữ máy không ngủ khi đang làm, tìm WebView2, hộp thoại |
| `paths.py` | Dữ liệu và giao diện nằm ở đâu, khi chạy từ mã nguồn và khi đã cài |

Biến môi trường:

| Biến | Tác dụng |
| --- | --- |
| `BOCBANG_DATA_DIR` | Để dữ liệu ở chỗ khác thay cho `%LOCALAPPDATA%\BocBang` |
| `BOCBANG_DEBUG_PORT` | Mở cổng gỡ lỗi của WebView2, để xem cửa sổ thật bằng DevTools ở `edge://inspect` |

Khi có lỗi, xem `%LOCALAPPDATA%\BocBang\logs\bocbang.log`.
