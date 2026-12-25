# 0002. Model nhận giọng nói

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Yêu cầu là model tiếng Anh tốt nhất hiện có, trọng số mở trên Hugging Face, chạy được trên máy chỉ có CPU.

## Quyết định

Dùng [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0) (2,1 tỷ tham số, Apache 2.0), bản nén [GGUF Q4_K_M](https://huggingface.co/handy-computer/cohere-transcribe-2.0-gguf), 1,4 GB.

## Vì sao

**Chính xác nhất trong các model mở chạy được một mình.** Theo [Open ASR Leaderboard](https://huggingface.co/spaces/hf-audio/open_asr_leaderboard) bản 1.21.0 (23/12/2026), tỷ lệ từ sai (WER) trung bình cho tiếng Anh, càng thấp càng tốt:

| Model | WER trung bình | WER với file dài |
| --- | --- | --- |
| **Cohere Transcribe 2.0** | **4,97** | **9,00** |
| Cohere Transcribe 2.0 nano | 5,77 | 9,48 |
| Qwen3-ASR 1.7B | 6,15 | |
| Parakeet Ultra | 6,56 | |
| Whisper large-v3-turbo | | 12,82 |

Hai mục mở xếp trên nó đều là nhiều model ghép lại, không dùng được ở đây: AISpeech-pro-1212 (4,70; nặng 45,6 GB; giấy phép riêng) và odesa-1-pro (4,96; nặng 140,7 GB; cấm dùng thương mại).

**Đủ nhanh trên CPU.** Đo với đoạn LibriSpeech 94 giây, 211 từ, 14 luồng:

| Model | Nhanh hơn thời gian thực | Từ sai | RAM cao nhất |
| --- | --- | --- | --- |
| **Cohere 2.0, Q4_K_M** | **7,6 lần** | **1,42%** | **1,7 GB** |
| Cohere 2.0, Q8 | 4,1 lần | 1,42% | 2,6 GB |
| Cohere 2.0 nano, Q8 | 16,2 lần | 2,84% | 0,8 GB |
| Parakeet Ultra, Q8 | 11,5 lần | 2,84% | 1,5 GB |
| Whisper large-v3-turbo, Q8 | chưa xong sau 45 giây | | |

**Nén mức Q4_K_M gần như không mất gì.** Trên trọn bộ LibriSpeech test-clean (2.620 câu), nhóm đóng gói đo WER 1,38 so với 1,37 của Q8 và 1,35 của bản gốc. Đổi lại nhanh gần gấp đôi và nhẹ hơn 0,9 GB RAM so với Q8.

**Tải thẳng được, không cần tài khoản.** Model không bị khoá, nên ứng dụng không bao giờ hỏi token Hugging Face.

## Điểm yếu đã gặp

**Hiếm khi có một đoạn ra chữ mà không có dấu câu.** Lúc đo chỉ gặp ở một đoạn của bản ghi 17 phút, còn 75 đoạn podcast và 70 đoạn giọng đọc khác đều bình thường. Model không có tuỳ chọn nào cho việc này. Nhận lại đoạn đó với chút khoảng lặng ở đầu thì dấu câu trở lại, nhưng chuyện hiếm như vậy chưa đáng để thêm một cơ chế chạy lại.

## Cách tải

Địa chỉ trong [`catalog.py`](../../packages/adapters/bocbang_adapters/model_store/catalog.py) ghim đúng một phiên bản và mã SHA-256. File trên mạng có đổi thì bản đã phát hành vẫn tải đúng file cũ, tải hỏng thì bị phát hiện. Model không nằm trong bản cài để bản cài chỉ nặng hơn 30 MB.

## Khi nào xem lại

Khi có model mở đơn lẻ vượt lên trên bảng xếp hạng và transcribe.cpp chạy được. Việc cần làm: sửa `catalog.py`, chạy test `real_model`, cập nhật số đo ở đây.

Model này hiểu 14 thứ tiếng, có cả tiếng Việt. Ứng dụng đang đặt cứng tiếng Anh theo yêu cầu, và mới chỉ được đo với tiếng Anh.
