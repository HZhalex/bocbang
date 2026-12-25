# Quyết định kỹ thuật (ADR)

Mỗi file ghi một quyết định có ảnh hưởng lâu dài. Khi đổi một quyết định, hãy viết file mới và ghi ở file cũ rằng nó đã được thay thế, đừng xoá: lý do cũ vẫn có ích cho người đến sau.

| Số | Quyết định |
| --- | --- |
| [0001](0001-kien-truc-va-cong-nghe.md) | Monorepo, kiến trúc sạch, và lý do chọn từng công nghệ |
| [0002](0002-model-nhan-giong-noi.md) | Dùng Cohere Transcribe 2.0, bản nén Q4_K_M |
| [0003](0003-chi-chay-cpu.md) | Chỉ chạy bằng CPU, qua transcribe.cpp |
| [0004](0004-hang-doi-tuan-tu.md) | Làm từng file một, dùng hết số nhân thật |
| [0005](0005-hoi-trang-thai-moi-giay.md) | Giao diện hỏi trạng thái mỗi giây |
| [0006](0006-tu-luu-file.md) | Tự mở hộp thoại lưu, không tải qua trình duyệt |
| [0007](0007-ffmpeg-chi-doc-am-thanh.md) | Tự dựng FFmpeg, chỉ giữ phần đọc âm thanh |

Mọi số đo tốc độ trong đây lấy trên cùng một máy: laptop Intel Core Ultra 5 125H (14 nhân, 18 luồng), RAM 16 GB, Windows 11, tháng 12/2026.
