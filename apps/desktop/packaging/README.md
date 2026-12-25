# packaging

Biến mã nguồn thành một file cài đặt mà người không rành máy tính dùng được.

| File | Nội dung |
| --- | --- |
| `bocbang.spec` | Công thức PyInstaller: gom Python, thư viện và giao diện vào `dist/BocBang/` |
| `installer.iss` | Công thức Inno Setup: tạo `dist/BocBang-Setup-….exe`, một trang, một nút, tiếng Việt |
| `bocbang.svg` | Biểu tượng gốc |
| `bocbang.ico` | Biểu tượng cho Windows, tạo từ file trên |
| `make-icon.mjs` | Tạo lại `.ico` sau khi sửa `.svg`: `node apps/desktop/packaging/make-icon.mjs` |

```powershell
uv run python tools/package.py              # chỉ dist/BocBang/BocBang.exe
uv run python tools/package.py --installer  # thêm file cài đặt, cần Inno Setup 6
uv run python tools/check_package.py        # dùng thử bản vừa dựng như một người dùng
```

Vài lựa chọn có chủ đích:

- **Cài cho riêng người dùng hiện tại**, nên không cần mật khẩu quản trị.
- **Một thư mục, không phải một file `.exe` duy nhất.** Mở nhanh hơn, và các DLL của FFmpeg vẫn thay được như giấy phép LGPL yêu cầu.
- **Mang theo giấy phép của mọi thư viện.** Thiếu một cái là lệnh đóng gói dừng lại. Nó cũng dừng nếu FFmpeg có phần GPL, vì khi đó cả bản cài phải theo GPL ([ADR 0007](../../../docs/adr/0007-ffmpeg-chi-doc-am-thanh.md)).
- **Không kèm model** (1,4 GB). Ứng dụng tự tải ở lần mở đầu.
- **Đang mở thì phải đóng ứng dụng rồi mới cài đè hay gỡ được.** Để Windows tự đóng thì không ổn: lúc đang bóc dở, ứng dụng hỏi lại người dùng, và Windows bỏ cuộc sau 5 giây.
- **Gỡ cài đặt sẽ hỏi** có xoá model và văn bản không, mặc định là giữ lại.
- `AppId` trong `installer.iss` không bao giờ được đổi, vì đó là cách bản mới nhận ra bản cũ.

File cài đặt chưa có chữ ký số nên Windows SmartScreen sẽ cảnh báo ở lần mở đầu. Muốn hết cảnh báo thì bản cài phải được ký: mua chứng chỉ ký mã, hoặc xin [SignPath Foundation](https://signpath.org) ký miễn phí cho dự án mã nguồn mở.
