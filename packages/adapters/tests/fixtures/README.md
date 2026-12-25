# File audio mẫu

| File | Là gì | Nguồn |
| --- | --- | --- |
| `librispeech.flac` | 64 giây đọc sách tiếng Anh | [LibriSpeech ASR corpus](https://www.openslr.org/12), giấy phép [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nhiều câu ngắn được ghép lại, có chèn khoảng lặng |
| `librispeech.txt` | Lời đúng của đoạn trên, để tính số từ sai | Cùng nguồn |
| `tone.aac`, `tone.aiff`, `tone.amr`, `tone.flac`, `tone.m4a`, `tone.mp3`, `tone.mp4`, `tone.ogg`, `tone.opus`, `tone.wav`, `tone.webm`, `tone.wma` | Cùng một tiếng 440 Hz dài 3 giây, ở mọi định dạng mà nút chọn file nhận. `tone.mp4` có hình, `tone.mp3` có ảnh bìa và tiêu đề `TITLEMARK` | ffmpeg |
| `tone-mono.mp3` | Cũng tiếng đó, một kênh, 22,05 kHz, để ghép sau `tone.mp3` thành file đổi định dạng giữa chừng | ffmpeg |
| `silent.mp4` | Một giây hình không có tiếng | ffmpeg |

Đoạn LibriSpeech cố ý dài hơn 35 giây, để test đi qua một chỗ cắt.

Tạo thêm một định dạng mới, ví dụ `.mka`:

```bash
ffmpeg -f lavfi -i "aevalsrc=0.3*sin(2*PI*440*t)|0.3*sin(2*PI*440*t):s=48000:d=3" -b:a 64k tone.mka
```
