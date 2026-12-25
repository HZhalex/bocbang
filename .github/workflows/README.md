# workflows

| File | Khi nào chạy | Việc |
| --- | --- | --- |
| `check.yml` | Mỗi lần đẩy lên `main` và mỗi pull request | Chạy [`tools/check.py`](../../tools/check.py) trên Windows |
| `release.yml` | Khi có tag `v…`, hoặc bấm tay | Dựng bản cài, cài lên một máy Windows sạch, dùng thử với model thật, gỡ ra, rồi đăng lên Releases |

Bấm tay thì `release.yml` làm đủ các bước trừ việc đăng, nên dùng để thử trước khi phát hành.

Quy ước:

- Mọi action bị ghim theo mã commit, không theo tag, vì tag có thể bị trỏ sang chỗ khác. Phiên bản ghi trong chú thích bên cạnh.
- Mặc định chỉ được đọc. Chỉ bước đăng bản cài có quyền ghi, và bước đó không chạy mã nào của dự án.

Thư mục `.github` không có README riêng, vì GitHub sẽ lấy nó hiện ở trang chủ thay cho README gốc.
