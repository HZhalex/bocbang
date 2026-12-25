<img src="apps/desktop/packaging/bocbang.svg" width="88" alt="">

# Bóc Băng

Chuyển nhiều file ghi âm tiếng Anh thành văn bản trong một lượt, ngay trên máy của bạn. Không cần card đồ hoạ, không cần tài khoản, không gửi file đi đâu.

![Cửa sổ Bóc Băng: danh sách file bên trái, văn bản đang đọc bên phải](docs/images/ung-dung.png)

- Kéo thả bao nhiêu file cũng được. Máy làm lần lượt, bạn đọc được phần đã xong ngay trong lúc chờ.
- Tải về dạng Word, `.txt` hoặc phụ đề `.srt`, từng file hoặc tất cả trong một file `.zip`.
- Dùng [Cohere Transcribe 2.0](https://huggingface.co/CohereLabs/cohere-transcribe-2.0), model mở chạy được một mình có tỷ lệ từ sai thấp nhất cho tiếng Anh trên Open ASR Leaderboard ngày 23/12/2026 ([vì sao chọn nó](docs/adr/0002-model-nhan-giong-noi.md)).

## Cài đặt

Cần Windows 10 (từ bản 1809) hoặc Windows 11, loại 64-bit, trống khoảng 2 GB ổ đĩa.

1. Vào trang [Releases](https://github.com/HZhalex/bocbang/releases/latest), tải file `BocBang-Setup-….exe` (khoảng 31 MB) rồi mở nó.
2. Windows có thể hiện **"Windows protected your PC"** vì bản cài chưa có chữ ký số. Bấm **More info**, rồi **Run anyway**.
3. Bấm **Cài đặt**, đợi xong thì bấm **Xong**.
4. Lần mở đầu, ứng dụng tự tải bộ nhận giọng nói (1,4 GB). Chỉ tải một lần, sau đó dùng không cần mạng. Bạn kéo file vào ngay trong lúc chờ cũng được.

Nếu Windows chặn hẳn và không có nút **Run anyway**, máy đó đang bật Smart App Control, thứ chỉ cho chạy phần mềm có chữ ký số. Muốn cài thì phải tắt nó trong Windows Security → App & browser control. Đây là lớp bảo vệ cho cả máy, nên hãy cân nhắc trước khi tắt.

## Nhanh và chính xác tới đâu

Chỉ dùng CPU, đo trên laptop Intel Core Ultra 5 125H (14 nhân) trừ khi ghi khác:

| Đo gì | Kết quả |
| --- | --- |
| Thời gian cho một giờ audio | khoảng 10 phút; máy ảo 4 luồng của GitHub: khoảng 25 phút |
| Từ sai | 3,0% với bản ghi 17 phút giọng đọc rõ (LibriSpeech) |
| RAM lúc đang bóc | khoảng 1,8 GB |

Ghi âm ồn, nhiều người nói chen nhau hoặc giọng nặng sẽ sai nhiều hơn. Máy dùng chip không có tập lệnh AVX, thường là Pentium và Celeron đời cũ, vẫn bóc đúng nhưng có thể [lâu hơn cả thời lượng file](docs/adr/0003-chi-chay-cpu.md).

**Chưa làm được:** chỉ nhận tiếng Anh, không ghi ai đang nói, và chỉ chạy trên Windows.

## Hỏi nhanh

**File của tôi có bị gửi lên mạng không?** Không. Ứng dụng chỉ dùng mạng để tải bộ nhận giọng nói ở lần đầu.

**Để máy đó rồi đi được không?** Được, miễn là máy đang cắm sạc: màn hình tắt như thường nhưng máy không tự ngủ trong lúc bóc. Khi chạy pin, nhiều laptop vẫn ngủ để giữ pin, và gập máy thì luôn ngủ. Mở lại là nó làm tiếp.

**Đóng ứng dụng giữa chừng thì sao?** Ứng dụng sẽ hỏi lại. Nếu vẫn đóng, file đang làm dở sẽ làm lại từ đầu ở lần mở sau, còn file đã xong và file đang chờ vẫn nguyên.

**Dữ liệu nằm ở đâu?** Trong `%LOCALAPPDATA%\BocBang`. Bản sao audio bị xoá ngay khi bóc xong; file gốc của bạn không bị đụng tới.

**Cập nhật thế nào?** Tải bản cài mới rồi cài đè lên. Văn bản và bộ nhận giọng nói giữ nguyên.

**Gỡ ra thế nào?** Settings → Apps → Bóc Băng → Uninstall. Ứng dụng sẽ hỏi có xoá luôn dữ liệu không.

**Bị lỗi?** Mở `%LOCALAPPDATA%\BocBang\logs\bocbang.log` và gửi kèm khi [báo lỗi](https://github.com/HZhalex/bocbang/issues). File này không chứa văn bản đã bóc, nhưng có thể có tên thư mục trên máy bạn.

---

## Dành cho người viết mã

Monorepo Python và TypeScript theo kiến trúc sạch: phụ thuộc chỉ đi từ ngoài vào trong, và có công cụ chặn nếu viết ngược.

```mermaid
flowchart TB
  web["apps/web<br>React"] -- HTTP --> server
  desktop["apps/desktop<br>cửa sổ Windows"] --> server["apps/server<br>FastAPI, hàng đợi"]
  server --> adapters["packages/adapters<br>model, audio, SQLite"]
  adapters --> core["packages/core<br>luật và use case"]
```

| Thư mục | Nội dung |
| --- | --- |
| [apps/](apps) | Những phần chạy được: cửa sổ, server, giao diện |
| [packages/](packages) | Lõi nghiệp vụ và các phần nối ra bên ngoài |
| [docs/](docs) | Vì sao chọn công nghệ này, model này, thiết kế này |
| [tools/](tools) | Lệnh kiểm tra và đóng gói |
| [third_party/](third_party) | Thư viện đọc audio tự dựng, và những giấy phép phải mang theo |
| [.github/workflows/](.github/workflows) | Kiểm tra và phát hành tự động |
| [.claude/](.claude) | Skill thiết kế đã dùng khi làm giao diện |

Mỗi thư mục có README riêng. Đọc [ADR 0001](docs/adr/0001-kien-truc-va-cong-nghe.md) trước để hiểu cả dự án.

### Chạy từ mã nguồn

Cần Windows, [uv](https://docs.astral.sh/uv/getting-started/installation/) (tự tải đúng bản Python) và [Node.js 24](https://nodejs.org).

```powershell
git clone https://github.com/HZhalex/bocbang
cd bocbang
uv sync
npm ci --prefix apps/web
npm run build --prefix apps/web
uv run python -m bocbang_desktop
```

Sửa giao diện và thấy ngay kết quả: chạy hai lệnh sau ở hai cửa sổ dòng lệnh, rồi mở `http://localhost:5173`.

```powershell
uv run python -m bocbang_server
npm run dev --prefix apps/web
```

### Kiểm tra

```powershell
uv run python tools/check.py
```

Lệnh này chạy đúng những gì GitHub chạy: test, kiểm kiểu, định dạng, luật kiến trúc, README. Test với model thật chỉ chạy khi có file model:

```powershell
$env:BOCBANG_TEST_MODEL = "$env:LOCALAPPDATA\BocBang\models\cohere-transcribe-2.0-Q4_K_M.gguf"
uv run pytest -m real_model
```

### Đóng gói và phát hành

```powershell
uv run python tools/package.py --installer
```

File cài đặt nằm trong `dist/`. Để phát hành: tăng `version` trong `pyproject.toml`, chạy `uv lock`, commit, rồi đẩy tag cùng số. GitHub sẽ dựng bản cài, cài thử trên máy sạch, và chỉ đăng lên Releases nếu mọi thứ chạy.

```powershell
git tag v0.2.0
git push origin v0.2.0
```

### Các file ở gốc

| File | Việc |
| --- | --- |
| `pyproject.toml` | Số phiên bản, các gói Python trong monorepo, cấu hình ruff, mypy, pytest và luật kiến trúc |
| `uv.lock` | Phiên bản chính xác của mọi thư viện Python |
| `.python-version` | Bản Python mà uv dùng |
| `.editorconfig`, `.gitattributes`, `.gitignore` | Quy ước file và những thứ không được commit |
| `LICENSE`, `NOTICE` | Giấy phép, và danh sách phần mềm đi kèm bản cài |

## Giấy phép

[Apache 2.0](LICENSE). Bản cài dùng các thư viện của [FFmpeg](https://ffmpeg.org) theo giấy phép LGPL-2.1, kèm [mã nguồn và cách dựng](third_party/pyav). Các phần mềm khác và model giữ giấy phép riêng, liệt kê trong [NOTICE](NOTICE).
