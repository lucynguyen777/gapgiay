# Gấp giấy • 01–20

Dùng cùng mã nguồn gapgiay tại 461e583. Mở index.csv để tìm tệp theo mã trong Excel. Bản đóng gói có sẵn kit/001 đến kit/020 và kit/common. Trong repo, chương trình đặt kết quả trong out/. Để kiểm tra lại gói tải về, chép kit và audio.json vào out/ của repo, chép studio vào thư mục gốc.

## Nghe và xem

- AM là bản phối hoàn chỉnh 24 kHz mono. VO là lời riêng của Heart, tiếng Anh Mỹ, tốc độ 0,97×. Dùng một trong hai khi dựng để tránh chồng giọng. Thời gian tính từ đầu tập, dùng kèm SRT cùng số trong docs/scripts.
- GapGiay-20-Mau.jpg minh họa thành phẩm bằng các đa giác, theo thứ tự trái sang phải, trên xuống dưới. Grip-01-20.jpg là hình thử nếp đầu bằng tay V5, cùng thứ tự.
- audio.json lưu số đo cho 20 bản phối. min_correlation là tương quan thấp nhất giữa một câu gốc và đoạn phối tương ứng. Cần nghe lại khi ghép phim.

## Dữ liệu dựng thử

Dùng mã tập và chỉ số thao tác để ghép GP, TY và HD. cue đánh số từ 1. Mỗi bước đăng ký lại mẫu trên khung 0–100, gốc trên trái, x sang phải và y xuống dưới. Đơn vị thời gian là giây. stock_mm ghi kích thước thật. Các phím chuyển động lấy mẫu xấp xỉ 30 Hz, nội suy theo cột thời gian.

- GP chứa điểm nhấc và đặt, trục nếp nếu có, cùng hình thành phẩm phẳng. TY chứa mục tiêu ngón, độ nâng, độ kẹp từ 0 tới 1 và điểm giữ. side dương là tay phải.
- HD chứa mũi tên Bézier bậc hai, nét đứt và lời gợi ý. wide và portrait là x, y, cạnh khung vuông tính theo pixel. Khi ghép, đặt lớp hướng dẫn sau lớp tay.
- VE chia đường bút theo thời gian. PM là mảnh phụ. KT dùng góc theo độ, hai hệ số co giãn và tham số cục bộ theo từng hiệu ứng.
- DC014–DC024 là tham số và chuyển động mẫu dùng chung. DC015 chỉ chứa khổ giấy.

rig.py mới dựng nếp đầu trong không gian 3D. Các bước tiếp theo dùng tọa độ từng cảnh, chưa nối lưới giấy liên tục và chưa giải va chạm. Hình thành phẩm là thiết kế đích. Cần gấp thử từng mẫu, nhất là mở thuyền, lộn nếp, lắp mảnh và bật ếch. Chưa kiểm tra tay cầm bút, phụ đề hoặc vùng an toàn trên phim hoàn chỉnh. Không đổi trạng thái duyệt trong Excel.

## Tạo lại từ thư mục gốc repo

Cài theo README của repo, kích hoạt môi trường Python rồi chạy trên CPU.

```bash
export PYTHONPATH=src:. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
make test
python tools/check_storyboards.py
python studio/audio.py
python studio/build.py
python studio/proof.py
python studio/rig.py
python studio/check.py
```

Lần chuẩn bị đầu cần tải các phụ thuộc đã ghim trong src/assets.py. check.py dùng bản Excel gốc, kiểm tra 139 mã đang ghi Cần làm, giải mã FLAC, đo bản phối, đối chiếu thời gian, kiểm tra khoảng cách giữa các đỉnh trong từng mảnh giấy ở nếp đầu và tạo index.csv. Chạy Python giữ bật assert.

## Ghi công

Arm motion adapted from The 100STYLE Dataset, Ian Mason (https://www.ianxmason.com/100style/), CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Neutral_ID excerpt retargeted, filtered and looped via youtube-phimtruong Motion V4.

WebXR generic hand (MIT), adapted for this lesson. https://github.com/immersive-web/webxr-input-profiles/tree/f4992299601614adbfefd398dc8e281556bb7444/packages/assets/profiles/generic-hand

MIT License

Copyright (c) 2019 Amazon

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is furnished
to do so, subject to the following conditions:

The above copyright notice and this permission notice (including the next
paragraph) shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS
FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS
OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF
OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
