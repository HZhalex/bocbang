# Test của desktop

`test_desktop.py` kiểm tra những phần không cần mở cửa sổ: server chỉ trả lời trong máy, mở lần thứ hai thì hiện cửa sổ đang có hoặc đợi bản cũ đóng xong, khoá tự nhả khi ứng dụng bị tắt ngang, bộ cài thấy được ứng dụng đang mở, máy chỉ bị giữ thức khi đang làm, đóng cửa sổ giữa chừng thì hỏi lại, lưu file ở nơi người dùng chọn, bấm huỷ, và file đang bị chương trình khác giữ.

```powershell
uv run pytest apps/desktop/tests
```

Cửa sổ thật được thử bởi [`tools/check_package.py`](../../../tools/check_package.py) trên bản đã đóng gói.
