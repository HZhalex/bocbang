# web

Giao diện, viết bằng React và TypeScript, dựng bằng Vite.

| Mục | Nội dung |
| --- | --- |
| [src/](src) | Mã nguồn |
| [e2e/](e2e) | Test trong trình duyệt thật với server thật |
| `index.html` | Trang duy nhất |
| `package.json`, `package-lock.json` | Thư viện. Hai gói font bị ghim đúng phiên bản, lý do ở [ghi chú thiết kế](../../docs/design/README.md) |
| `vite.config.ts` | Dựng trang, chuyển `/api` sang server khi phát triển, cấu hình Vitest |
| `playwright.config.ts` | Test trình duyệt chạy trên Edge, cùng nhân với WebView2 |
| `tsconfig.json` | TypeScript ở mức kiểm tra chặt nhất |
| `run-vitest.mjs` | Chạy Vitest từ đường dẫn thật, vì terminal của VS Code ghi ổ đĩa bằng chữ thường làm Vitest không tìm thấy test |

```powershell
npm ci             # một lần đầu
npm run dev        # trang tự cập nhật ở http://localhost:5173, cần server chạy ở cổng 8756
npm test           # test đơn vị
npm run build      # kiểm kiểu và dựng vào dist/
npm run e2e        # test trình duyệt, cần build trước
```
