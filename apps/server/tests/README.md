# Test của server

`test_server.py` chạy server thật với ổ đĩa và SQLite thật; chỉ model và phần tải model là bản giả. Các tình huống chính: một mẻ file từ lúc thêm đến lúc tải `.zip`, file hỏng nằm lẫn file tốt, tắt mở lại, thêm file khi model chưa về, ổ đĩa đầy, và trang web lạ gọi vào.

```powershell
uv run pytest apps/server/tests
```
