# File audio mẫu

| File | Là gì | Nguồn |
| --- | --- | --- |
| `librispeech.flac` | 64 giây đọc sách tiếng Anh | [LibriSpeech ASR corpus](https://www.openslr.org/12), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nhiều câu ngắn được ghép lại, có chèn khoảng lặng |
| `librispeech.txt` | Lời đúng của đoạn trên, để tính số từ sai | Cùng nguồn |
| `tone.ogg`, `tone.wma` | Một tiếng bíp ngắn, để thử hai định dạng PyAV đọc được nhưng không ghi được | Tạo bằng ffmpeg |

Đoạn LibriSpeech cố ý dài hơn 35 giây, để test đi qua một chỗ cắt.
