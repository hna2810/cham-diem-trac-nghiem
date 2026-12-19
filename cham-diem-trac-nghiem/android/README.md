# Chấm Phiếu 1.1 cho Android 8 trở lên

Cài Cham-Phieu-1.1.apk trực tiếp trên bản 1.0 để giữ bài đã lưu. Ứng dụng hoạt động ngoại tuyến. Dữ liệu bản 0.x thuộc gói khác.

## Đáp án

Mỗi đợt dùng một đáp án chung. Chọn Chụp phiếu đáp án và đặt cả bốn góc phiếu trong khung. Ứng dụng tự đưa đáp án vào bảng sau hai lần đọc trùng nhau. Bạn cũng có thể chọn ảnh có sẵn hoặc nhập theo bảng.

- Phần I có 40 hàng. Chọn A, B, C hoặc D. Chạm lại để bỏ chọn.
- Phần II có 8 hàng và các cột a, b, c, d. Chạm để chuyển giữa Đúng, Sai và trống.
- Phần III có 6 câu. Mỗi số dài tối đa 4 ký tự, kể cả dấu âm và dấu phẩy.

Bỏ trống câu không dùng. Kiểm tra cả ba phần trước khi lưu. Khi thay đổi đáp án, ứng dụng tính lại điểm các bài đã lưu. Điểm mỗi câu phần I là 0,25 và phần III là 0,5. Phần II lần lượt được 0 / 0,1 / 0,25 / 0,5 / 1 điểm. Tổng quy về thang 10.

## Chấm và xuất

Quét tự động hoặc chọn nhiều ảnh gốc chưa có vòng màu chấm điểm. Chờ báo lưu rồi đổi bài. Chạm vào bài để xem ảnh, kiểm tra và sửa kết quả. Kiểm tra cảnh báo trước khi sử dụng điểm.

Ảnh tên lấy từ dòng 4 trên mẫu phiếu hiện tại sau khi căn thẳng. Không nhận dạng chữ. Chữ nằm ngoài vùng này có thể bị cắt. Bản cập nhật sẽ thử cắt ảnh tên cho bài cũ nếu còn ảnh gốc.

Chọn Xuất Excel để lưu tệp XLSX có ảnh tên ở cột C. Dùng trình đọc hỗ trợ hình ảnh nhúng. Tệp chứa thông tin cá nhân, chỉ chia sẻ với người có quyền xem. CSV trong Tùy chọn chỉ lưu văn bản. Xuất trước khi xóa đợt hoặc gỡ ứng dụng.

## Kiểm tra và biên dịch

Bộ đọc Java trên máy tính khớp bảng tham chiếu với 4 phiếu gốc và 20 biến thể. 26 ảnh đã chấm có vòng màu bị chặn. Đã kiểm tra ảnh nhúng và vị trí từng hàng trên 4 bài. Chưa kiểm thử camera và giao diện trên điện thoại thật.

Dùng build.ps1 với JDK 17, SDK 35 và build tools trong android-omr-tools ở hồ sơ người dùng. Khóa ký nằm ngoài Git trong .android-omr-release của tài khoản Windows. Mật khẩu được bảo vệ bằng DPAPI. Cần giữ khóa và quyền truy cập tài khoản để ký bản cập nhật.
