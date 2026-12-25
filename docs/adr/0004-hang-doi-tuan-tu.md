# 0004. Làm từng file một

Trạng thái: áp dụng từ 12/2026.

## Bối cảnh

Nhu cầu chính là đưa vào nhiều file cùng lúc. Có hai cách xử lý: chạy nhiều file song song, hoặc xếp hàng làm lần lượt.

## Quyết định

Nhận bao nhiêu file cũng được, nhưng chỉ bóc **một file mỗi lúc**, và cho nó dùng **đúng số nhân thật** của CPU.

## Vì sao

Một file đã dùng hết CPU. Đo với hai đoạn 60 giây:

| Cách làm | File đầu xong sau | Cả hai xong sau |
| --- | --- | --- |
| **Lần lượt, 14 luồng mỗi file** | **7,5 giây** | khoảng 15 giây |
| Song song, 7 luồng mỗi file | 13,6 giây | 13,6 giây |

Song song chỉ nhanh hơn khoảng 10% khi tính tổng, nhưng bắt người dùng đợi gần gấp đôi mới có file đầu tiên để đọc.

Về số luồng, đo với một đoạn 30 giây (bản Q8):

| Số luồng | 4 | 6 | 8 | 14 (nhân thật) | 18 (cả siêu luồng) |
| --- | --- | --- | --- | --- | --- |
| Nhanh hơn thời gian thực | 3,4 | 3,2 | 3,4 | **4,3** | chưa xong sau 40 giây |

Dùng cả siêu luồng làm máy chậm hẳn. Vì vậy `physical_cores()` đếm nhân thật, không dùng con số mặc định của Python.

## Hệ quả

- File dài được cắt thành đoạn tối đa 35 giây, tại chỗ yên lặng nhất trong 5 giây cuối, đúng cách mã gốc của model làm. Văn bản và tiến độ được lưu sau mỗi đoạn, nên đọc được phần đã xong trong lúc phần còn lại đang chạy.
- Bỏ một file đang chạy thì nó dừng ở cuối đoạn hiện tại, chậm nhất vài giây.
- Đóng ứng dụng giữa chừng thì file đang dở được làm lại từ đầu ở lần mở sau. Các file chờ và văn bản đã xong giữ nguyên.
- Một file hỏng không làm dừng các file còn lại.
