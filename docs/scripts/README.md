# Gấp giấy tiếng Anh · Tập 01–20

[Matrix gốc](../matrix/GapGiay-vidIQ-100-50.csv) · [Báo cáo vidIQ](../matrix/GapGiay-vidIQ-100-50.pdf) · [Quy ước giọng đọc](../../AGENTS.md)

Mở tên từng mẫu để xem lời đọc và động tác. Thời lượng tính cả khoảng nghỉ cho người xem gấp theo. Cột **Giọng** chỉ tính các câu Kokoro Heart ở tốc độ 0,97×. Mốc video dùng 30 hình/giây. Bản ngang và dọc dùng chung giọng và phụ đề.

| Tập | Mẫu | Tổng | Giọng | Câu | Kịch bản máy đọc | Phụ đề |
|---:|---|---:|---:|---:|---|---|
| 01 | [Mặt mèo](01-cat.md) | 53 s | 28.80 s | 14 | [JSON](01-cat.json) | [SRT](01-cat.srt) |
| 02 | [Trái tim](02-heart.md) | 54 s | 28.65 s | 13 | [JSON](02-heart.json) | [SRT](02-heart.srt) |
| 03 | [Cá đuôi quạt](03-fish.md) | 56 s | 31.85 s | 14 | [JSON](03-fish.json) | [SRT](03-fish.srt) |
| 04 | [Mặt cáo](04-fox.md) | 53 s | 30.31 s | 14 | [JSON](04-fox.json) | [SRT](04-fox.srt) |
| 05 | [Mặt thỏ](05-bunny.md) | 54 s | 28.54 s | 14 | [JSON](05-bunny.json) | [SRT](05-bunny.srt) |
| 06 | [Máy bay phi tiêu](06-dart.md) | 55 s | 30.04 s | 13 | [JSON](06-dart.json) | [SRT](06-dart.srt) |
| 07 | [Tên lửa](07-rocket.md) | 52 s | 28.18 s | 13 | [JSON](07-rocket.json) | [SRT](07-rocket.srt) |
| 08 | [Thiên nga](08-swan.md) | 57 s | 32.11 s | 14 | [JSON](08-swan.json) | [SRT](08-swan.srt) |
| 09 | [Kẹp sách tim](09-heart-bookmark.md) | 56 s | 33.13 s | 14 | [JSON](09-heart-bookmark.json) | [SRT](09-heart-bookmark.srt) |
| 10 | [Thuyền giấy](10-boat.md) | 59 s | 34.71 s | 14 | [JSON](10-boat.json) | [SRT](10-boat.srt) |
| 11 | [Bướm](11-butterfly.md) | 56 s | 30.31 s | 13 | [JSON](11-butterfly.json) | [SRT](11-butterfly.srt) |
| 12 | [Kẹp góc sách](12-corner-bookmark.md) | 54 s | 30.04 s | 14 | [JSON](12-corner-bookmark.json) | [SRT](12-corner-bookmark.srt) |
| 13 | [Phong bì](13-envelope.md) | 58 s | 33.15 s | 14 | [JSON](13-envelope.json) | [SRT](13-envelope.srt) |
| 14 | [Tulip có cành](14-tulip.md) | 57 s | 31.91 s | 13 | [JSON](14-tulip.json) | [SRT](14-tulip.srt) |
| 15 | [Nấm đỏ](15-mushroom.md) | 52 s | 30.49 s | 14 | [JSON](15-mushroom.json) | [SRT](15-mushroom.srt) |
| 16 | [Vịt con](16-duck.md) | 55 s | 29.95 s | 14 | [JSON](16-duck.json) | [SRT](16-duck.srt) |
| 17 | [Cây lá rộng](17-apple-tree.md) | 53 s | 28.97 s | 14 | [JSON](17-apple-tree.json) | [SRT](17-apple-tree.srt) |
| 18 | [Chim đậu cành](18-bird.md) | 56 s | 34.24 s | 14 | [JSON](18-bird.json) | [SRT](18-bird.srt) |
| 19 | [Sao phẳng](19-star.md) | 58 s | 30.76 s | 14 | [JSON](19-star.json) | [SRT](19-star.srt) |
| 20 | [Ếch nhảy](20-frog.md) | 59 s | 36.82 s | 14 | [JSON](20-frog.json) | [SRT](20-frog.srt) |

## Dùng khi dựng

- Tập 01–10 thuộc lô mở màn. Tập 11–20 thuộc lô mở rộng. Bài Paper puppy là mẫu tham chiếu riêng.
- Mỗi dòng trong `lines` chứa thời điểm bắt đầu theo giây và lời thoại tiếng Anh. `directions_vi` cùng thứ tự, chỉ dành cho người dựng. Khoảng giữa hai câu là thời gian hoàn thành động tác.
- Giữ điểm gấp và đầu bút trong vùng an toàn của cả hai máy. Chỉ phát tiếng giấy khi tay chạm giấy. Hạ nhạc dưới lời đọc. Dành cảnh cuối cho thành phẩm.
- Đây là kịch bản có căn giờ bằng giọng tổng hợp Heart. Cần gấp thử, lập hình học và biên đạo từng mẫu trước khi dựng video. Trình dựng hiện tại vẫn dành cho Paper puppy.
- Sau khi cài môi trường theo [README](../../README.md), chạy `make prepare` rồi `PYTHONPATH=src python tools/check_storyboards.py` để kiểm tra lại lời, phụ đề và khoảng nghỉ.
