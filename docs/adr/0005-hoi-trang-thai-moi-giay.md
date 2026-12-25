# 0005. Giao diện hỏi trạng thái mỗi giây

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Danh sách file, tiến độ và văn bản đổi liên tục trong lúc máy làm việc. Giao diện phải biết những thay đổi đó.

## Quyết định

Mỗi giây giao diện gọi `GET /api/state` một lần và vẽ lại theo câu trả lời. Không dùng WebSocket hay Server-Sent Events.

## Vì sao

- Hai bên nằm trên cùng một máy và chỉ có một người dùng, nên một lần hỏi gần như không tốn gì.
- Mỗi đoạn audio mất vài giây để bóc. Biết trễ tối đa một giây là đủ.
- Câu trả lời luôn là toàn bộ trạng thái, nên không có chuyện lỡ một tin nhắn rồi hiển thị sai mãi. Không cần viết phần nối lại khi mất kết nối.
- Ba lần hỏi liên tiếp không có trả lời nghĩa là phần xử lý đã dừng, và giao diện báo ngay cho người dùng.

## Đổi lại

Thay đổi hiện chậm tối đa một giây. Sau khi người dùng tự thêm, bỏ hay thử lại một file, giao diện hỏi lại ngay nên không thấy trễ.

Nếu sau này có nhiều người dùng chung một server thì nên xem lại.
