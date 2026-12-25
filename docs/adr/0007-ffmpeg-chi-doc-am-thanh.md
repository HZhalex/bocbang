# 0007. Tự dựng FFmpeg, chỉ giữ phần đọc âm thanh

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Ứng dụng đọc audio bằng PyAV, và gói PyAV trên PyPI kèm sẵn FFmpeg. Bản FFmpeg đó có x264 và x265, hai bộ nén video mà người ngoài chỉ được dùng miễn phí theo giấy phép GPL ([giải thích của nhóm PyAV](https://github.com/PyAV-Org/PyAV/issues/2270)). Phát hành chúng trong bản cài thì cả bản cài phải theo GPL, trong khi dự án này chọn Apache 2.0.

Mà ứng dụng không nén gì, cũng không cần đọc hình.

## Quyết định

Dựng FFmpeg 9.1 từ mã nguồn gốc, chỉ bật những phần cần: đọc mọi loại file, giải mã mọi loại âm thanh mà bản thân FFmpeg làm được. Không có phần hình, không có phần nén, không nối mạng, không thư viện ngoài. Sau đó dựng PyAV 19.1.0 trên bản FFmpeg này.

Công thức nằm ở [`third_party/pyav`](../../third_party/pyav). GitHub chạy nó rồi đăng kết quả ở một trang Releases riêng, cạnh mã nguồn FFmpeg đã dùng. `uv.lock` ghim đúng gói đó theo mã băm, nên lập trình viên chỉ cần `uv sync` như trước, không phải cài trình biên dịch.

| | Gói trên PyPI | Gói tự dựng |
| --- | --- | --- |
| Giấy phép của phần đi kèm | LGPL-3.0, cộng GPL-2.0 của x264 và x265 | LGPL-2.1 |
| Thư viện đi kèm | 27 file DLL, 81,5 MB | 7 file DLL, 8,1 MB |
| Bản cài Bóc Băng | 48,6 MB | 31,5 MB |

## Đọc có giống bản cũ không

- **Từng mẫu âm thanh**, trên 66 file thuộc hơn 30 định dạng: 46 file giống hệt từng bit. 20 file còn lại lệch nhiều nhất 1,5 × 10⁻⁷, tức bit cuối cùng của số thực, do hai trình biên dịch làm tròn khác nhau.
- **Văn bản** từ bản ghi 17 phút: cùng tỷ lệ từ sai 3,00%, khác nhau ở ba từ và dấu câu của một đoạn. Đó là độ nhạy của model, không phải do FFmpeg: cộng nhiễu ngẫu nhiên cỡ 10⁻⁷ vào âm thanh của bản cũ cũng làm đoạn đó đổi y như vậy.
- **File hỏng**: 17.100 file bị làm hỏng ngẫu nhiên, không lần nào sập.

## Đã cân nhắc

- **Giữ gói trên PyPI, phát hành bản cài theo GPL-3.0.** Không phải viết gì thêm, nhưng ai phát hành lại bản cài cũng phải lo cung cấp mã nguồn của mọi thư viện trong đó, và trái với giấy phép đã chọn.
- **Gọi một `ffmpeg.exe` riêng.** Các bản LGPL dựng sẵn nặng hơn 100 MB hoặc bị xoá sau một thời gian, nên vẫn phải tự dựng, lại phải viết lại phần đọc audio.
- **Bộ giải mã có sẵn của Windows (Media Foundation).** Mỗi bản Windows đọc được một danh sách định dạng khác nhau, và bản Windows N không có nó.
- **soundfile, miniaudio.** Không đọc được M4A, định dạng ghi âm mặc định của iPhone.

## Đổi lại

- Muốn dùng PyAV mới hơn phải chạy lại workflow `pyav` và sửa một địa chỉ. Nếu một ngày PyAV phát hành bản không có phần GPL, hãy quay lại dùng gói trên PyPI và bỏ thư mục này.
- FFmpeg này không ghi được file, nên test dùng [file mẫu](../../packages/adapters/tests/fixtures) thay vì tự tạo âm thanh lúc chạy.
- Thiếu vài định dạng âm thanh của game cũ, thứ nhóm FFmpeg chỉ cho dựng cùng GPL.
