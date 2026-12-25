# tools

Lệnh dùng cho cả dự án. Chạy ở thư mục gốc, sau `uv sync`.

| File | Việc |
| --- | --- |
| `check.py` | Chạy mọi kiểm tra mà GitHub chạy, nhiều việc cùng lúc, chỉ in ra chỗ hỏng |
| `check_readmes.py` | Mỗi thư mục phải có README nhắc tới mọi thứ nằm cạnh nó, và không link nào được chết |
| `package.py` | Dựng `dist/BocBang/BocBang.exe`, thêm `--installer` để dựng cả file cài đặt |
| `check_package.py` | Dùng thử file `.exe` như một người dùng: thêm file, đợi văn bản, tải về, mở lần nữa, đóng cửa sổ |
| [tests/](tests) | Test cho `check_readmes.py` |

```powershell
uv run python tools/check.py
uv run python tools/package.py --installer
uv run python tools/check_package.py
```

`check_package.py` dùng một thư mục dữ liệu trống, nên nó tải lại model 1,4 GB như lần mở đầu. Đã có sẵn file thì thêm `--model đường-dẫn.gguf`.
