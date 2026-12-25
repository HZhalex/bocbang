# export

| File | Nội dung |
| --- | --- |
| `exporters.py` | Tạo `.txt`, `.docx`, `.srt`, và gói nhiều file vào `.zip` |

Cách chia đoạn và chia phụ đề không nằm ở đây mà ở `layout.py` trong `core`, để mọi định dạng chia giống nhau.

Thêm định dạng mới: viết một lớp có `media_type` và `render`, thêm tên vào `ExportFormat` trong `ports.py`, nối ở `services.py`, rồi thêm vào `types.ts` và `FORMATS` trong `Reader.tsx` bên giao diện.
