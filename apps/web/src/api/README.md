# api

| File | Nội dung |
| --- | --- |
| `client.ts` | Từng lời gọi HTTP. Thao tác thay đổi dữ liệu luôn kèm header `X-BocBang` |
| `useAppState.ts` | Hỏi trạng thái mỗi giây, báo khi server ngừng trả lời ([ADR 0005](../../../../docs/adr/0005-hoi-trang-thai-moi-giay.md)) |
| `useUploads.ts` | Gửi các file lần lượt theo tên, để danh sách giữ đúng thứ tự "Bài 2" trước "Bài 10" |
| `save.ts` | Lưu file: hộp thoại Windows trong ứng dụng, tải thường trong trình duyệt ([ADR 0006](../../../../docs/adr/0006-tu-luu-file.md)) |
