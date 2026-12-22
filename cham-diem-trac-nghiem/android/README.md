# Chấm Phiếu 1.2 cho Android 8 trở lên

Cài Cham-Phieu-1.2.apk trực tiếp trên bản 1.1 cùng chữ ký. Không gỡ bản cũ trước khi cập nhật. Ứng dụng giữ dữ liệu cũ ở **Đợt chấm cũ** và dựng ảnh có dấu chấm từ ảnh gốc khi cần.

## Đề đã lưu

Chọn **Đổi / tạo đề** để tạo mới hoặc mở lại đề. Chụp phiếu đáp án, chọn ảnh hoặc nhập bảng. Đặt tên đề và mã ba chữ số nếu muốn kiểm tra mã trên phiếu. Khi chụp đáp án, kiểm tra mã tự điền. Để trống mã nếu chấp nhận mọi mã trên phiếu. Mỗi đề có đáp án, bảng điểm và ảnh riêng. Cùng số báo danh có thể làm nhiều đề. Khi sửa đáp án, chỉ bài trong đề đang mở được tính lại.

- Phần I có 40 hàng. Chọn A, B, C hoặc D. Chạm lại để bỏ chọn.
- Phần II có 8 hàng và các cột a, b, c, d. Chạm để chuyển giữa Đúng, Sai và trống.
- Phần III có 6 câu. Mỗi số dài tối đa 4 ký tự, kể cả dấu âm và dấu phẩy.

Bỏ trống câu không dùng. Kiểm tra cả ba phần trước khi lưu. Khi thay đổi đáp án, ứng dụng tính lại điểm các bài đã lưu. Điểm mỗi câu phần I là 0,25 và phần III là 0,5. Phần II lần lượt được 0 / 0,1 / 0,25 / 0,5 / 1 điểm. Tổng quy về thang 10.

## Chấm và xuất

Chọn **Quét tự động** và giữ đủ bốn góc phiếu trong khung khoảng 4 giây. Ứng dụng đối chiếu ít nhất ba lần đọc trùng nhau và chọn ảnh rõ, ít cảnh báo. Đổi phiếu giữa chừng hoặc mất nét sẽ đặt lại bộ đếm. Chờ báo lưu trước khi đổi bài. **Chọn nhiều ảnh** xử lý ngay các ảnh gốc trong máy.

**Ảnh đã chấm** cho phép xem từng phiếu và phóng to bằng cách chạm ảnh. Vòng xanh chỉ đáp án đúng, dấu đỏ chỉ bài sai hoặc thiếu. Danh sách bên dưới đối chiếu từng lỗi với đáp án, kể cả từng ý Đúng/Sai. Chạm thẻ học sinh để sửa kết quả và xem lại ảnh gốc.

**Xuất Excel** lưu riêng đề đang mở. Cột C chứa ảnh họ tên từ dòng 4 trên phiếu, J chứa ảnh toàn bài đã đánh dấu, K ghi lỗi và đáp án, L ghi tên đề. Ảnh tên có thể bị cắt nếu viết ngoài vùng quy định. Có thể kéo lớn ảnh trong Excel. CSV chỉ chứa văn bản. Ảnh lưu trong vùng riêng của ứng dụng. Xuất trước khi xóa đề hoặc gỡ ứng dụng. Giữ kín tệp có thông tin học sinh.

## Kiểm tra và biên dịch

GradeTest kiểm tra điểm, lỗi sai, mã đề và cửa sổ 4 giây. BookTest tạo Excel bằng ảnh giả lập để kiểm tra vị trí ảnh. Chưa kiểm thử camera và giao diện trên điện thoại Android thật.

Dùng build.ps1 với JDK 17, SDK 35 và build tools trong android-omr-tools ở hồ sơ người dùng. Khóa ký nằm ngoài Git trong .android-omr-release của tài khoản Windows. Mật khẩu được bảo vệ bằng DPAPI. Cần giữ khóa và quyền truy cập tài khoản để ký bản cập nhật.
