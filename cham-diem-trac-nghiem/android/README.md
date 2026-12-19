# Chấm Phiếu Android 1.0 · ngoại tuyến

Cài Cham-Phieu-1.0.apk trên Android 8 trở lên. Ứng dụng không yêu cầu Internet. Bản 1.0 cài riêng với các bản 0.x. Dữ liệu cũ không tự chuyển. Hãy xuất CSV từ ứng dụng cũ trước khi gỡ.

1. Nhập đáp án hoặc chọn ảnh phiếu đáp án. Kiểm tra và sửa trước khi lưu. Mỗi đợt dùng một đáp án chung cho mọi mã đề.
2. Phần I nhập liên tiếp các chữ A–D. Phần II nhập nhóm bốn ý Đ/S, ví dụ ĐSSĐ ____ SĐSS để bỏ câu 2. Phần III nhập các số cách nhau bằng khoảng trắng. Dùng _ cho câu trống. Dấu * là ô tô nhiều.
3. Chọn nhiều ảnh hoặc quét tự động. Khi quét, giữ trọn bốn góc trong khung. Chờ báo lưu rồi đổi bài. Ảnh có cảnh báo cần xác nhận khi quét. Khi chọn nhiều ảnh, ứng dụng lưu bài có cảnh báo để kiểm tra sau.
4. Dừng quét và nhấn thanh dưới cùng để xem ảnh, sửa bài, đổi đáp án hoặc xuất CSV. Nhập cột SBD và mã đề dưới dạng văn bản trong Excel để giữ số 0 đầu. Xuất trước khi xóa đợt hoặc gỡ ứng dụng. CSV không chứa ảnh.
5. Điểm mỗi câu phần I là 0,25 và phần III là 0,5. Phần II lần lượt được 0 / 0,1 / 0,25 / 0,5 / 1 điểm. Tổng quy về thang 10.

**Kiểm tra thủ công mọi bài trước khi dùng điểm.** Dùng ảnh gốc. Bộ đọc Java trên máy tính khớp từng câu và điểm với bảng tham chiếu trên 4 ảnh gốc và 20 biến thể xoay hoặc thu nhỏ kèm nén. 26 ảnh có vòng màu của lần chấm cũ đều bị chặn. Các phép thử này không bảo đảm kết quả trên mọi ảnh. Chưa xác minh bằng chấm tay hoặc thử camera trên thiết bị Android thật. Kết quả có thể khác sau khi nén ảnh. Chưa hỗ trợ nhập Excel, nhiều đáp án trong một đợt hay xuất ảnh có đánh dấu.

## Biên dịch

Dùng build.ps1 với JDK 17, SDK 35 và build tools trong thư mục android-omr-tools ở hồ sơ người dùng. Khóa ký nằm ngoài Git trong .android-omr-release của tài khoản Windows. Mật khẩu được bảo vệ bằng DPAPI. Cần giữ khóa và quyền truy cập tài khoản để ký bản cập nhật. Có thể chạy GradeTest bằng JDK với Grade.java. Các tệp Python và máy chủ dành cho phiên bản cũ.
