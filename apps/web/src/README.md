# src

| Mục | Nội dung |
| --- | --- |
| `main.tsx` | Nạp font, CSS rồi vẽ `App` |
| `App.tsx` | Ghép danh sách bên trái với trang đọc bên phải, giữ file đang chọn |
| [domain/](domain) | Kiểu dữ liệu, cách tính phần trăm và thời gian, mọi câu có số |
| [api/](api) | Nói chuyện với server |
| [features/](features) | Các phần nhìn thấy trên màn hình |
| [styles/](styles) | Màu, font, bố cục |
| `App.test.tsx` | Test cả giao diện với một server giả đặt ở lớp mạng |
| `test-setup.ts` | Chuẩn bị chung cho test |

`domain` là hàm thuần, không dùng React. `features` không tự gọi `fetch`, mọi lời gọi đi qua `api`.
