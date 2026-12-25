# pyav

[PyAV](https://github.com/PyAV-Org/PyAV) đọc audio qua các thư viện của FFmpeg. Bản trên PyPI kèm hai bộ nén video theo giấy phép GPL mà ứng dụng không dùng tới, nên thư mục này dựng lại PyAV với một FFmpeg chỉ biết đọc âm thanh. Lý do đầy đủ và số đo nằm ở [ADR 0007](../../docs/adr/0007-ffmpeg-chi-doc-am-thanh.md).

| File | Nội dung |
| --- | --- |
| `build.sh` | Tải mã nguồn FFmpeg và PyAV, đối chiếu mã băm, biên dịch, đóng thành một gói Python |

Không ai phải chạy nó trên máy mình: `uv sync` tải gói đã dựng sẵn từ [Releases](https://github.com/HZhalex/bocbang/releases), theo địa chỉ và mã băm ghi trong `uv.lock`.

## Dựng lại, hoặc lên phiên bản mới

1. Sửa phiên bản và mã băm ở đầu `build.sh`. Giữ nguyên PyAV mà chỉ đổi cách dựng thì tăng `BUILD`.
2. Đẩy lên `main`, rồi vào tab Actions trên GitHub, bấm chạy workflow [`pyav`](../../.github/workflows/pyav.yml). Khoảng 10 phút sau nó đăng gói mới, nếu test đọc audio đều đạt.
3. Sửa địa chỉ của `av` trong `pyproject.toml` ở gốc, chạy `uv lock`, `uv sync`, rồi `uv run python tools/check.py`.
4. Sửa phiên bản và địa chỉ trong `NOTICE`.

Đừng xoá các trang Releases có tên `pyav-…`. Những bản Bóc Băng đã phát hành trỏ tới đó để đưa mã nguồn FFmpeg, như giấy phép LGPL yêu cầu.
