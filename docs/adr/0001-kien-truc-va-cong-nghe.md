# 0001. Kiến trúc và công nghệ

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Cần một ứng dụng chạy tại máy, nhận nhiều file audio tiếng Anh cùng lúc và trả về văn bản. Máy người dùng thường không có card đồ hoạ. Ứng dụng phải đưa được cho người không rành máy tính, và mã nguồn phải để người khác sửa tiếp được.

## Quyết định

**Một monorepo.** Giao diện, server và cửa sổ luôn phát hành cùng nhau, chung một số phiên bản. Đổi API thì phần giao diện dùng nó đổi ngay trong cùng một commit.

**Kiến trúc sạch, phụ thuộc chỉ đi vào trong.**

```mermaid
flowchart TB
  web["apps/web<br>React"] -- HTTP --> server
  desktop["apps/desktop<br>cửa sổ"] --> server["apps/server<br>API, ghép nối"]
  server --> adapters["packages/adapters<br>model, audio, SQLite"]
  adapters --> core["packages/core<br>luật và use case"]
```

`core` không biết gì về model, cơ sở dữ liệu hay web, nên chạy hết test của nó chưa tới một giây. Model nhận giọng nói thay đổi rất nhanh; muốn đổi thì chỉ viết lại một adapter. Quy tắc này không dựa vào trí nhớ: `import-linter` chạy trong mỗi lần kiểm tra và báo lỗi nếu có `import` đi ngược.

## Vì sao chọn từng công nghệ

| Việc | Chọn | Lý do | Đã cân nhắc |
| --- | --- | --- | --- |
| Ngôn ngữ phần lõi | Python 3.12 | PyAV giải mã audio ngay trong tiến trình; pywebview dùng cửa sổ có sẵn của Windows; mã tham chiếu của các model giọng nói viết bằng Python nên dễ đối chiếu và dễ đổi model | NestJS: làm được, vì transcribe.cpp cũng có bản TypeScript. Nhưng phải kèm và điều khiển một `ffmpeg.exe` riêng, và cửa sổ thường phải dùng Electron |
| HTTP API | FastAPI | Giao diện chạy được trong trình duyệt thường khi phát triển; test gọi API không cần mở cửa sổ; nhận file lớn theo từng phần | Gọi thẳng Python từ cửa sổ: không test được bằng trình duyệt |
| Cửa sổ | pywebview + WebView2 | WebView2 có sẵn trong Windows 11, tự cập nhật | Electron: kèm nguyên một trình duyệt. Tauri: thêm Rust mà vẫn phải kèm Python |
| Giao diện | React 19, TypeScript, Vite | Nhiều thứ đổi cùng lúc (danh sách, tiến độ, văn bản) nên cần giao diện theo trạng thái; Testing Library test đúng thứ người dùng thấy; dễ tìm người bảo trì nhất | Vue, Svelte: làm được tương đương. HTML thuần: phải tự đồng bộ trạng thái |
| Lưu danh sách và văn bản | SQLite | Có sẵn trong Python; một file; tiến độ và văn bản được ghi cùng lúc nên tắt ngang không lệch | File JSON: hỏng nếu tắt giữa lúc ghi. PostgreSQL: người dùng phải cài server |
| Đọc audio | PyAV | Kèm sẵn thư viện FFmpeg nên người dùng không phải cài gì; đọc từng phần nên file dài không chiếm RAM. FFmpeg là bản tự dựng, xem [0007](0007-ffmpeg-chi-doc-am-thanh.md) | soundfile: không đọc được M4A, AAC, WMA |
| Chạy model | transcribe.cpp | Xem [0003](0003-chi-chay-cpu.md) | |
| File Word | python-docx | Tạo `.docx` thật, không cần cài Word | |
| Thư viện Python | uv | Một file khoá cho cả monorepo, tự tải đúng bản Python | pip: không hiểu monorepo |
| Đóng gói | PyInstaller, Inno Setup | Bản một thư mục mở nhanh, và giữ các DLL của FFmpeg thay thế được như giấy phép LGPL yêu cầu; cài cho riêng người dùng nên không cần quyền quản trị | MSIX: phải có chứng chỉ ký số được tin cậy mới cài được |
| Test | pytest, Vitest, Playwright | Playwright chạy trên Edge, cùng nhân với WebView2 | |
| Kiểm mã | ruff, mypy `strict`, import-linter | Bắt lỗi kiểu, lỗi thói quen và lỗi kiến trúc trước khi chạy | |

Thư viện chuẩn được ưu tiên: tải model dùng `urllib`, cơ sở dữ liệu dùng `sqlite3`. Chỗ nào thư viện chuẩn không đủ thì mới thêm, ví dụ [`truststore` cho việc kiểm tra chứng chỉ](../../packages/adapters/bocbang_adapters/model_store/README.md). Mỗi thư viện thêm vào là một thứ phải cập nhật và đóng gói.

## Đổi lại

- Chỉ chạy trên Windows. Phần dính tới Windows nằm gọn trong `apps/desktop`; các phần còn lại không phụ thuộc hệ điều hành nhưng chưa được thử ở nơi khác.
- Hai ngôn ngữ trong một dự án. Đường ranh là HTTP API, mô tả ở `schemas.py` và `types.ts`; đổi bên này phải đổi bên kia.
