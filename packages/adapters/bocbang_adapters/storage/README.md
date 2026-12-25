# storage

| File | Nội dung |
| --- | --- |
| `sqlite_jobs.py` | Danh sách file và văn bản, trong một file SQLite. Tiến độ và văn bản của mỗi đoạn được ghi cùng một giao dịch |
| `file_sources.py` | Bản sao audio chờ bóc. Đặt tên theo mã của file, không theo tên người dùng đưa vào, nên tên lạ không thể trỏ ra ngoài thư mục |

Bản sao audio bị xoá ngay khi bóc xong. Văn bản ở lại đến khi người dùng bỏ file khỏi danh sách.
