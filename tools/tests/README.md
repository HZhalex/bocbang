# Test của tools

`test_check_readmes.py` thử bộ kiểm tra README với các dự án giả nhỏ: thiếu README, file mới chưa ai nhắc tới, link chết.

```powershell
uv run pytest tools/tests
```

`package.py` và `check_package.py` không có test riêng: quy trình phát hành trên GitHub chạy cả hai với bản cài thật.
