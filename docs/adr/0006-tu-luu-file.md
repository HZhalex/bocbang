# 0006. Tự mở hộp thoại lưu file

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Cách thông thường để tải file từ một trang web là để trình duyệt tự tải. Khi thử trên máy thật, file `.zip` lúc được lúc không.

Nguyên nhân là Internet Download Manager, phần mềm khá phổ biến ở Việt Nam và có trên máy thử. Nó chen vào mọi phản hồi có ghi `Content-Disposition: attachment` rồi trả cho trang một phản hồi rỗng. Đo trong Edge, gọi cùng một địa chỉ:

| Phản hồi của server | Trang nhận được |
| --- | --- |
| Có `attachment` | rỗng, 600 trên 600 lần |
| Có `inline`, hoặc không ghi gì | đủ file, 100 trên 100 lần |
| Có `attachment`, gọi từ chương trình không phải trình duyệt | đủ file, 200 trên 200 lần |

## Quyết định

- Trong ứng dụng, nút tải gọi thẳng Python (`PageApi.save`). Python mở hộp thoại "Save as" của Windows rồi tự ghi file. Không có gì đi qua đường tải của trình duyệt.
- API xuất file ghi `inline`, để khi mở giao diện bằng trình duyệt lúc phát triển thì vẫn lưu được.
- Phản hồi không có tên file thì bị coi là lỗi, để không bao giờ lưu một file rỗng mà báo là xong.

## Đổi lại

Có hai đường lưu file: một trong ứng dụng, một trong trình duyệt. Cả hai nằm trong [`save.ts`](../../apps/web/src/api/save.ts) và đều có test.
