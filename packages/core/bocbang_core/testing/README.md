# testing

Đồ dùng chung cho test của mọi gói.

| File | Nội dung |
| --- | --- |
| `fakes.py` | Bản giả của từng `port`: kho chứa trong bộ nhớ, model nói theo kịch bản, bộ tải model dựng sẵn lỗi |
| `job_repository_contract.py` | Bộ luật mà mọi nơi lưu danh sách phải tuân theo |

Bản giả trong bộ nhớ và SQLite thật cùng chạy một bộ luật `JobRepositoryContract`. Nhờ vậy test dùng bản giả vẫn đáng tin: hai bên không thể cư xử khác nhau mà không ai biết.
