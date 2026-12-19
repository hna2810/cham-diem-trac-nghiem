# Chấm Phiếu Android 0.2 · thử nghiệm ngoại tuyến

Cài Cham-Phieu-Offline.apk trên Android 8 trở lên. Ứng dụng không yêu cầu Internet. Bản này dùng cùng mã ứng dụng và khóa thử nghiệm với bản 0.1.

1. Nhập đáp án hoặc chọn ảnh phiếu đáp án. Kiểm tra và sửa trước khi lưu. Mỗi đợt dùng một đáp án chung cho mọi mã đề.
2. Phần I nhập liên tiếp các chữ A–D. Phần II nhập nhóm bốn ý Đ/S, ví dụ ĐSSĐ ____ SĐSS để bỏ câu 2. Phần III nhập các số cách nhau bằng khoảng trắng. Dùng _ cho câu trống. Dấu * là ô tô nhiều.
3. Chọn nhiều ảnh hoặc quét tự động. Khi quét, giữ trọn bốn góc trong khung. Chờ báo lưu rồi đổi bài. Ảnh có cảnh báo cần xác nhận khi quét. Khi chọn nhiều ảnh, ứng dụng lưu bài có cảnh báo để kiểm tra sau.
4. Dừng quét và nhấn thanh dưới cùng để xem ảnh, sửa bài, đổi đáp án hoặc xuất CSV. Nhập cột SBD và mã đề dưới dạng văn bản trong Excel để giữ số 0 đầu. Xuất trước khi xóa đợt hoặc gỡ ứng dụng. CSV không chứa ảnh.
5. Điểm mỗi câu phần I là 0,25 và phần III là 0,5. Phần II lần lượt được 0 / 0,1 / 0,25 / 0,5 / 1 điểm. Tổng quy về thang 10.

**Kiểm tra thủ công mọi bài trước khi dùng điểm.** Khi thử bộ đọc Java trên máy tính với 26 ảnh, 16 bài cho cùng điểm với bộ đọc Python. Chưa xác minh bằng chấm tay hoặc thử camera trên thiết bị Android thật. Kết quả có thể khác sau khi nén ảnh. Chưa hỗ trợ nhập Excel, nhiều đáp án trong một đợt hay xuất ảnh có đánh dấu.

## Biên dịch

Dùng build.ps1 với JDK 17, SDK 35 và build tools trong thư mục android-omr-tools ở hồ sơ người dùng. Khóa ký thử nghiệm nằm ngoài Git. Có thể chạy GradeTest bằng JDK với Grade.java. Các tệp Python và máy chủ dành cho phiên bản cũ.
