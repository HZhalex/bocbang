# core

Trái tim của ứng dụng: một file audio đi qua những trạng thái nào, văn bản được chia đoạn ra sao, hàng đợi chạy theo thứ tự nào. Không có dòng nào ở đây biết đến model, cơ sở dữ liệu hay web.

| Mục | Nội dung |
| --- | --- |
| [bocbang_core/](bocbang_core) | Mã nguồn |
| [tests/](tests) | Test, chạy xong trong chưa tới một giây |
| `pyproject.toml` | Khai báo gói. Danh sách `dependencies` để trống có chủ đích |

```powershell
uv run pytest packages/core/tests
```
