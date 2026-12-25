# model_store

Đưa model (1,4 GB) về máy ở lần mở đầu.

| File | Nội dung |
| --- | --- |
| `catalog.py` | Dùng file nào: địa chỉ, kích thước, mã SHA-256. Ghim đúng một phiên bản |
| `http_model_store.py` | Tải, tải tiếp sau khi mất mạng hoặc tắt ứng dụng, kiểm mã, kiểm chỗ trống trên ổ đĩa |

File đang tải có đuôi `.part`. Nó chỉ được đổi sang tên thật sau khi mã SHA-256 khớp, nên hễ thấy file mang tên thật là dùng được.

Chứng chỉ HTTPS do chính Windows kiểm tra, qua thư viện `truststore`. Windows mới cài chỉ có sẵn vài chứng chỉ gốc và nạp thêm khi có chương trình hỏi tới; Python tự kiểm tra nên không bao giờ hỏi, và lần tải đầu sẽ hỏng trên những máy đó.

Đổi model: sửa `catalog.py`, chạy test với model thật, rồi cập nhật [ADR 0002](../../../../docs/adr/0002-model-nhan-giong-noi.md).
