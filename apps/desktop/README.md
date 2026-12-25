# desktop

Thứ người dùng thấy và bấm vào: một cửa sổ Windows bình thường. Mọi thứ dính tới Windows nằm gọn trong thư mục này.

| Mục | Nội dung |
| --- | --- |
| [bocbang_desktop/](bocbang_desktop) | Mã nguồn |
| [packaging/](packaging) | Biểu tượng, công thức tạo file `.exe` và file cài đặt |
| [tests/](tests) | Test |
| `pyproject.toml` | Khai báo gói |

Mở từ mã nguồn (dựng giao diện trước bằng `npm run build` trong `apps/web`):

```powershell
uv run python -m bocbang_desktop
```

Cách này dùng chung dữ liệu với bản đã cài trên máy. Muốn tách riêng thì đặt biến `BOCBANG_DATA_DIR` trước khi chạy.
