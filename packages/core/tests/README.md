# Test của core

| File | Kiểm tra |
| --- | --- |
| `test_domain.py` | Luật: chia đoạn, phụ đề, trạng thái, tên file |
| `test_application.py` | Use case với bản giả: nhiều file xong đúng thứ tự, một file lỗi không chặn cả hàng, tắt ứng dụng giữa chừng không mất file |

```powershell
uv run pytest packages/core/tests
```
