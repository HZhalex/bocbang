# packages

Phần không biết mình đang được chạy ở đâu: trong cửa sổ, sau một server, hay trong test.

| Gói | Việc |
| --- | --- |
| [core/](core) | Luật nghiệp vụ và use case. Không dùng thư viện ngoài |
| [adapters/](adapters) | Nối `core` với thế giới thật: audio, model, ổ đĩa, định dạng file |

`adapters` được phép dùng `core`. Chiều ngược lại bị `import-linter` chặn, quy tắc nằm trong [`pyproject.toml`](../pyproject.toml) ở gốc.
