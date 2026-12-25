# adapters

Mỗi thư mục con nối `core` với một thứ bên ngoài. Các adapter không gọi lẫn nhau, nên thay một cái không động tới cái khác.

| Mục | Nội dung |
| --- | --- |
| [bocbang_adapters/](bocbang_adapters) | Mã nguồn |
| [tests/](tests) | Test với file thật, SQLite thật, server tải giả, và model thật nếu có |
| `pyproject.toml` | Các thư viện ngoài: PyAV, NumPy, transcribe-cpp, python-docx, psutil, truststore |

```powershell
uv run pytest packages/adapters/tests
```
