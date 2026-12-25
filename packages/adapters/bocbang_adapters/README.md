# bocbang_adapters

| Thư mục | Cài đặt giao diện nào trong `ports.py` | Dùng gì |
| --- | --- | --- |
| [audio/](audio) | `AudioReader` | PyAV (FFmpeg), NumPy |
| [speech/](speech) | `SpeechEngine` | transcribe.cpp |
| [model_store/](model_store) | `ModelStore` | `urllib`, truststore |
| [storage/](storage) | `JobRepository`, `SourceStore` | `sqlite3`, ổ đĩa |
| [export/](export) | `TranscriptExporter`, `Archiver` | python-docx, `zipfile` |

Muốn thay một phần, ví dụ model khác: viết lớp mới có cùng các hàm, rồi đổi một dòng ở [`services.py`](../../../apps/server/bocbang_server/services.py).
