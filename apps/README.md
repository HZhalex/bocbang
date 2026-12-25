# apps

Những phần chạy được.

| Thư mục | Việc |
| --- | --- |
| [desktop/](desktop) | Thứ người dùng mở: cửa sổ Windows, hộp thoại lưu file, và cách đóng gói |
| [server/](server) | HTTP API trong máy, hàng đợi chạy nền, và nơi ghép mọi phần lại với nhau |
| [web/](web) | Giao diện React hiện trong cửa sổ đó |

Khi mở ứng dụng, `desktop` khởi động `server` ở một cổng ngẫu nhiên mà chỉ máy này gọi được, rồi mở cửa sổ trỏ vào đó. `server` trả về các trang do `web` dựng sẵn.
