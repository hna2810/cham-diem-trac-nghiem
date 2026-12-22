# Chấm phiếu trắc nghiệm THPT 2025

Phần mềm chấm điểm phiếu trả lời trắc nghiệm mẫu THPT 2025 (môn Toán), chạy hoàn toàn trên máy, không cần Internet.

- **Phiếu:** Số báo danh, mã đề, Phần I (40 câu ABCD), Phần II (8 câu Đúng/Sai), Phần III (6 câu trả lời ngắn)
- **Chụp bằng điện thoại cũng được:** tự nắn thẳng nhờ 4 ô vuông đen ở góc; ảnh xoay ngang/lộn ngược/nghiêng vẫn đọc
- **Đọc được bút chì, bút bi xanh, bút đỏ;** ô tẩy chưa sạch / tô mờ / tô 2 ô được khoanh vàng "cần xem lại"
- **Đáp án:** chụp một phiếu đã tô, hoặc nhập tay bằng Excel; nhiều mã đề; câu để trống = đề không có câu đó
- **Kết quả:** ảnh bài có ghi điểm + khoanh đúng/sai, và file Excel (bảng điểm, chi tiết, thống kê câu sai)

## Bản 1.2

- Trên Windows, chạy `MO_CHAM_PHIEU.bat` để dùng giao diện lưu nhiều đề trên máy này với Python 3. Mở lại cùng trình duyệt và địa chỉ để dùng dữ liệu cũ.
- Trên [Android](android/README.md) hoặc [iPhone](ios/README.md), tạo đề bằng ảnh hoặc nhập tay, đặt tên và chọn mã ba chữ số nếu cần. Chọn đề trước khi chấm. Quét tự động cần khoảng 4 giây ổn định. Trong **Ảnh đã chấm**, chạm ảnh để phóng to và đối chiếu lỗi. Excel có ảnh tên, toàn phiếu và danh sách câu sai theo từng học sinh.
- Khi dùng trang mạng nội bộ `CHAM_TREN_DIEN_THOAI.bat`, chọn mã đề từ danh sách đã tải hoặc để máy chọn theo mã trên phiếu. Lọc theo đề trước khi xuất Excel. Bản chấm thư mục và mạng nội bộ lưu ảnh vào `ket_qua/anh_da_cham` và nhúng ảnh vào Excel.
- Các bản dùng vùng lưu trữ riêng. Không xóa dữ liệu ứng dụng hoặc trình duyệt trước khi xuất kết quả.

## Cài đặt
```
pip install -r requirements.txt
```

## Dùng
| | |
|---|---|
| Chấm cả thư mục | bỏ ảnh vào `bai_thi/`, đáp án vào `dap_an/`, chạy `CHAM_DIEM.bat` |
| Chấm trên điện thoại | chạy `CHAM_TREN_DIEN_THOAI.bat`, điện thoại cùng wifi quét mã QR |

Chi tiết: xem [HUONG_DAN.txt](HUONG_DAN.txt). Điểm từng phần chỉnh trong `cau_hinh.json`.

## Cấu trúc
- `app/omr.py` — đọc phiếu (tìm mốc, nắn thẳng, căn khối, đo độ mực)
- `app/cham.py` — đáp án, tính điểm, vẽ lên ảnh, xuất Excel, chấm cả thư mục
- `app/web.py`, `app/web.html` — trang chấm trên điện thoại (mạng nội bộ)
