# server

HTTP API chạy ngay trong máy người dùng, cùng hàng đợi xử lý phía sau nó.

| Mục | Nội dung |
| --- | --- |
| [bocbang_server/](bocbang_server) | Mã nguồn |
| [tests/](tests) | Test gọi API từ đầu đến cuối |
| `pyproject.toml` | Khai báo gói |

Chạy riêng server khi phát triển (cổng 8756, dữ liệu để trong thư mục `data/` ở gốc, đổi bằng biến `BOCBANG_DATA_DIR`):

```powershell
uv run python -m bocbang_server
```
