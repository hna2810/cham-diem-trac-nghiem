# Chấm Phiếu • Android thử nghiệm 0.1

## Thử trên điện thoại

1. Cài Cham-Phieu-Test.apk từ Desktop trên máy Android 8 trở lên. Đây là gói ký thử nghiệm.
2. Chuẩn bị đáp án trong dap_an như bản PC. Dùng một kỳ thi cho mỗi phiên. Excel ưu tiên hơn ảnh cùng mã. Chạy CHAM_ANDROID.bat và giữ cửa sổ mở. Khởi động lại nếu thay đáp án.
3. Dùng cùng Wi-Fi riêng. Nhập IPv4 nội bộ và mã 8 số máy tính hiển thị. Máy chủ dùng TCP 8766, không mở cổng ra Internet. Nếu Windows hỏi về kết nối, chỉ cho phép mạng riêng. HTTP truyền ảnh và mã không mã hóa. Dùng phiếu thử không có thông tin thật.
4. Quét tự động cần quyền camera sau. Đặt phiếu thẳng, đủ bốn góc, tránh bóng. Chờ báo Đã lưu trước khi đổi bài. Ứng dụng lấy khung nét nhất trong nhóm bốn mẫu. Hai lượt đọc giống nhau và không cảnh báo mới tự lưu. Nếu có cảnh báo, xem danh sách rồi quét lại hoặc xác nhận trong ba phút. SBD thiếu sẽ phải bấm quét tiếp sau khi lưu.
5. Chọn nhiều ảnh mở trình chọn của Android. Nhấn giữ để chọn nhiều ảnh nếu cần. Giữ ứng dụng mở tới khi đủ số ảnh. Bài nghi vấn được lưu có đánh dấu, hãy xem cột Cần xem lại trong Excel. Ảnh lỗi bị bỏ qua và có số thứ tự trên điện thoại.
6. Dừng quét để xem kết quả. Mỗi lần mở máy chủ tạo phiên mới trong ket_qua/Android_... với bang_diem.xlsx, anh_goc và anh_da_cham. Đóng Excel khi đang chấm. Ảnh gốc ở đây là JPEG app gửi sau khi lấy khung hình hoặc thu nhỏ. Mỗi SBD hợp lệ chỉ lưu một lần mỗi phiên. Khi thiếu SBD chỉ phát hiện trùng nếu dữ liệu ảnh giống hệt. Kiểm tra lại trước khi công bố điểm.
7. Đóng cửa sổ máy chủ khi xong. Lịch sử trên điện thoại chỉ là tạm thời.

## Phát triển

Chạy python -B android/test_server.py và python -B android/compare.py từ thư mục dự án với bộ ảnh thử JPG và đáp án tương ứng. Không đưa dữ liệu học sinh lên Git.
Máy này có JDK 17 và Android SDK 35 trong thư mục android-omr-tools dưới hồ sơ người dùng. Dùng android/build.ps1 để tạo APK. Khóa test chỉ dùng nội bộ. Chưa hỗ trợ iOS hoặc chấm độc lập trên điện thoại.
