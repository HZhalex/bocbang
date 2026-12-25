# licenses

Hầu hết thư viện mang sẵn giấy phép trong gói của mình, và [`bocbang.spec`](../../apps/desktop/packaging/bocbang.spec) chép chúng vào bản cài. Thư mục này giữ những văn bản còn thiếu, chép nguyên văn.

| File | Của phần nào | Nguồn |
| --- | --- | --- |
| `proxy_tools.txt` | `proxy_tools`, thư viện mà pywebview cần | [jtushman/proxy_tools](https://github.com/jtushman/proxy_tools/blob/master/LICENSE.txt) |
| `python.txt` | Python và các thư viện nằm trong nó, như OpenSSL, libffi, expat | [Tài liệu của Python 3.12.16](https://github.com/python/cpython/blob/v3.12.16/Doc/license.rst) |
| `webview2.txt` | Các DLL WebView2 đi cùng pywebview | [Microsoft.Web.WebView2 1.0.3856.49](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3856.49) |

Thêm một thư viện Python không có giấy phép ở cả hai nơi thì lệnh đóng gói sẽ dừng lại và nói tên nó.
