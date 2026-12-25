# 0003. Chỉ chạy bằng CPU, qua transcribe.cpp

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Máy của người dùng thường không có card đồ hoạ rời. Ứng dụng phải chạy giống nhau trên mọi máy, không bắt người dùng cài driver.

## Quyết định

Chạy model bằng [transcribe.cpp](https://github.com/handy-computer/transcribe.cpp) (giấy phép MIT, dựa trên ggml), chỉ dùng CPU. Phiên bản được ghim đúng `0.6.0`, vì thư viện còn trẻ và mỗi bản mới có thể đổi kết quả.

## Vì sao

- Chạy trực tiếp file GGUF đã nén, thứ giúp model 2,1 tỷ tham số chỉ cần 1,7 GB RAM.
- Kèm sẵn nhiều bản thư viện cho từng đời CPU, từ x64 thường đến AVX-512, và tự chọn bản hợp máy lúc mở.
- Trả về mốc thời gian từng từ, cần cho phụ đề và để chia đoạn.
- Nhóm viết nó cũng là nhóm đóng gói bản GGUF đang dùng, và công bố sai số của từng mức nén.

Thư viện có kèm phần chạy bằng card đồ hoạ (Vulkan). Bản cài bỏ file đó: nó nặng 43 MB và không bao giờ được dùng tới.

## Máy đời cũ thì sao

Đo trên cùng một laptop với 64 giây audio, ép thư viện dùng bản dành cho CPU cũ hơn:

| CPU có tập lệnh | Nhanh hơn thời gian thực |
| --- | --- |
| AVX2 (Intel Core từ 2013) | 6 lần |
| AVX (Intel Core từ 2011) | 4,5 lần |
| không có cả hai | 0,6 lần, tức lâu hơn cả thời lượng file |

Độ chính xác như nhau. Máy thật đời đó ít nhân hơn nên còn chậm hơn nữa. Chip không có AVX ngày nay chủ yếu là Pentium và Celeron: [dòng này chỉ có AVX2 từ cuối 2020](https://www.tomshardware.com/news/intels-latest-celeron-and-pentium-cpus-finally-get-avx2-avx-512-support), và sau đó vẫn còn mẫu không có.

## Đã cân nhắc

- **PyTorch / Transformers**: mã gốc của model, nhưng kéo theo cả một nền tảng huấn luyện mà ứng dụng chỉ dùng một góc.
- **whisper.cpp, faster-whisper**: chỉ chạy họ Whisper, kém chính xác hơn (xem [0002](0002-model-nhan-giong-noi.md)).
- **ONNX Runtime**: model này chưa có bản ONNX chính thức, chỉ có bản do người dùng tự chuyển.

## Đổi lại

Máy có card đồ hoạ mạnh không được tận dụng. Nếu sau này cần, việc phải làm nằm trong `TranscribeCppEngine` và `bocbang.spec`; không phần nào khác biết model đang chạy ở đâu.
