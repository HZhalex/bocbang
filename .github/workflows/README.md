# workflows

| File | Khi nào chạy | Việc |
| --- | --- | --- |
| `check.yml` | Mỗi lần đẩy lên `main` và mỗi pull request | Chạy [`tools/check.py`](../../tools/check.py) trên Windows |
| `release.yml` | Khi có tag `v…`, hoặc bấm tay | Dựng bản cài, dùng thử nó trên hai đời Windows, rồi đăng lên Releases |
| `pyav.yml` | Chỉ khi bấm tay | [Dựng thư viện đọc audio](../../third_party/pyav), thử nó, rồi đăng ở một trang Releases riêng cho `uv sync` tải về |

Bấm tay thì `release.yml` làm đủ các bước trừ việc đăng, nên dùng để thử trước khi phát hành.

Dùng thử nghĩa là: cài, cài đè như khi cập nhật, bóc một file với model thật, rồi gỡ sạch. Máy dùng thử chưa từng có Bóc Băng và được làm cho giống máy của người dùng mới: thư mục cài và thư mục dữ liệu có dấu tiếng Việt, và không có sẵn chứng chỉ gốc nào ngoài của Microsoft.

GitHub không có máy Windows 10 và 11, chỉ có bản Server cùng thời: 2022 và 2025.

Quy ước:

- Mọi action bị ghim theo mã commit, không theo tag, vì tag có thể bị trỏ sang chỗ khác. Phiên bản ghi trong chú thích bên cạnh.
- Mặc định chỉ được đọc. Chỉ bước đăng lên Releases có quyền ghi, và bước đó không chạy mã nào của dự án.

Thư mục `.github` không có README riêng, vì GitHub sẽ lấy nó hiện ở trang chủ thay cho README gốc.
