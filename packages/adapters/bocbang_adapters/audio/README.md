# audio

Biến mọi loại file audio thành những đoạn ngắn đúng dạng model cần: một kênh, 16 kHz.

| File | Nội dung |
| --- | --- |
| `pyav_reader.py` | Mở file và giải mã dần từng phần, nên file dài mấy tiếng cũng không chiếm RAM. Gặp chỗ hỏng thì bỏ qua đúng chỗ đó, giữ phần còn lại |
| `quiet_split.py` | Cắt thành đoạn tối đa 35 giây, tại 100 ms yên lặng nhất trong 5 giây cuối, để không cắt ngang một từ |

Con số 35 và 5 giây lấy từ bộ xử lý gốc của Cohere Transcribe 2. Độ chính xác nhà phát hành công bố được đo với đúng cách cắt đó, nên đừng đổi khi chưa đo lại.
