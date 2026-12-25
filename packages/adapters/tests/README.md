# Test của adapters

| File | Kiểm tra |
| --- | --- |
| `test_audio.py` | Đọc các định dạng thường gặp, file hỏng, file tải dở, video không tiếng, cắt đoạn không mất mẫu nào |
| `test_speech.py` | Bộ nhận giọng nói. Phần dùng model thật chỉ chạy khi có model |
| `test_model_store.py` | Tải model từ một server giả biết ngắt kết nối và gửi sai nội dung |
| `test_storage.py` | SQLite tuân theo bộ luật chung, chịu được nhiều luồng, còn nguyên sau khi mở lại |
| `test_export.py` | Nội dung file xuất ra mở được và đúng |
| [fixtures/](fixtures) | File audio mẫu |

Chạy cả phần dùng model thật:

```powershell
$env:BOCBANG_TEST_MODEL = "$env:LOCALAPPDATA\BocBang\models\cohere-transcribe-2.0-Q4_K_M.gguf"
uv run pytest packages/adapters/tests -s
```

Đường dẫn trên là nơi ứng dụng đã cài để model. Test này cho phép sai tối đa 5% số từ trên đoạn mẫu; bản hiện tại sai 1,99%.
