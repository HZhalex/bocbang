# Thiết kế giao diện

Giao diện không do người viết mã tự nghĩ ra. Nó theo [skill frontend-design](../../.claude/README.md) của Anthropic: nêu hướng thiết kế trước, so sánh, chọn, rồi mới viết mã. Ba hướng được dựng thành trang thật với cùng nội dung, nằm ở [mockups/](mockups). Chủ dự án chọn hướng 2.

## Hướng được chọn: Bàn đọc

Người dùng làm hai việc: đưa file vào, rồi đọc văn bản. Màn hình chia đúng theo hai việc đó. Bên trái là **mặt bàn** xanh cổ vịt chứa các file. Bên phải là **trang giấy** trắng. File đang mở là mảnh giấy nối liền từ mặt bàn sang trang giấy, nên nhìn là biết đang đọc file nào.

Điểm nhấn duy nhất là **màu bút dạ vàng**. Nó chỉ xuất hiện khi máy đang làm việc hoặc đang chờ bạn: thanh tiến độ, lớp phủ lúc kéo file vào, viền khi chọn bằng bàn phím.

## Màu

Khai báo ở [`tokens.css`](../../apps/web/src/styles/tokens.css). Đừng viết mã màu mới thẳng vào chỗ khác.

| Tên | Màu | Dùng cho |
| --- | --- | --- |
| `--desk` | `#0e4a4c` | Mặt bàn, nền cửa sổ lúc mới mở |
| `--page` | `#fbfdfc` | Trang giấy, file đang mở |
| `--margin` | `#e3eeeb` | Nút phụ, khu chuẩn bị lần đầu |
| `--ink` | `#132a2b` | Chữ, nút chính |
| `--marker` | `#ffe45c` | Bút dạ: tiến độ, kéo thả, viền chọn |
| `--fault` | `#a3301c` | Lỗi, nút bỏ file |

## Chữ

- **Bricolage Grotesque** cho giao diện.
- **Literata** cho văn bản đã bóc. Đây là font làm ra để đọc sách điện tử, hợp với việc đọc dài. Dòng dài tối đa 64 ký tự.

Hai gói font bị **ghim đúng phiên bản** trong `package.json` (`5.3.2` và `5.3.1`). Bản 6.0.0 của cả hai vẽ sai dấu huyền trên ề, ầ, ồ khi chữ đó đứng sau một chữ khác: "nhiều" thành "nhiêù". Test `accents sit on their letters` kiểm tra nét vẽ thật và sẽ báo nếu lỗi này quay lại khi nâng cấp.

## Lời văn

- Gọi đúng thứ người dùng thấy: "bộ nhận giọng nói", không phải "model"; "đang bóc", không phải "processing".
- Lỗi phải nói chuyện gì xảy ra và làm gì tiếp. Không xin lỗi, không hiện mã lỗi.
- Nút nói đúng việc nó làm, và báo xong ngay tại chỗ: "Chép văn bản" thành "Đã chép".
- Không đoán. Chưa đo được tốc độ máy thì không hiện thời gian còn lại.

Mọi câu có số và trạng thái nằm ở [`words.ts`](../../apps/web/src/domain/words.ts).

## Biểu tượng

Sóng âm màu bút dạ biến thành các dòng chữ trắng, trên nền mặt bàn. Đọc được từ cỡ 16 px. File gốc: [`bocbang.svg`](../../apps/desktop/packaging/bocbang.svg).

## Khi sửa giao diện

Chụp lại và nhìn đủ các trạng thái: chưa có file, đang tải bộ nhận giọng nói, mất mạng, đang bóc, đã xong, file hỏng, hỏi trước khi bỏ, đang kéo file vào, và cửa sổ nhỏ nhất (860 x 560).
