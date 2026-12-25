# api

| File | Nội dung |
| --- | --- |
| `routes.py` | Chuyển HTTP thành lời gọi use case. Không chứa luật nghiệp vụ |
| `schemas.py` | Hình dạng JSON trả về. Đổi ở đây thì đổi cả `apps/web/src/domain/types.ts` |
| `guard.py` | Chặn trang web khác trong trình duyệt gọi vào ứng dụng |

| Đường dẫn | Việc |
| --- | --- |
| `GET /api/state` | Toàn bộ danh sách, tình trạng model, tốc độ máy. Giao diện gọi mỗi giây |
| `POST /api/jobs?name=…` | Thêm một file; nội dung file là thân của yêu cầu |
| `GET /api/jobs/{id}/text` | Văn bản đến lúc này, chia sẵn thành đoạn |
| `POST /api/jobs/{id}/retry` | Thử lại |
| `DELETE /api/jobs/{id}` | Bỏ file và văn bản của nó |
| `GET /api/jobs/{id}/export?format=…` | Một file: `txt`, `docx` hoặc `srt` |
| `GET /api/export?format=…` | Mọi file đã xong, trong một `.zip` |
| `POST /api/model/download` | Tải tiếp model sau khi lỗi |

**Vì sao phải có `guard.py`:** một trang web bất kỳ đang mở trong trình duyệt cũng gửi được yêu cầu tới `127.0.0.1`. Server chỉ nhận yêu cầu có tên máy là `127.0.0.1` hoặc `localhost`, và mọi thao tác thay đổi dữ liệu phải có header `X-BocBang`, thứ mà trang web khác không gửi được nếu không xin phép.
