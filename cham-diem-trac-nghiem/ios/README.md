# Chấm Phiếu cho iPhone

[Mở bằng Safari](https://hna2810.github.io/cham-diem-trac-nghiem/)

## Cài từ Safari

1. Mở liên kết bằng Safari, chọn Chia sẻ → Thêm vào MH chính → Thêm.
2. Mở ứng dụng từ biểu tượng mới khi còn mạng. Chờ dòng “Sẵn sàng ngoại tuyến” rồi bắt đầu nhập đáp án. Mỗi lần cài hoặc trình duyệt có thể có vùng lưu trữ riêng.
3. Chụp phiếu đáp án, chọn ảnh có sẵn hoặc nhập bảng. Bỏ trống câu không dùng. Kiểm tra cả ba phần trước khi lưu. Mỗi đợt dùng một đáp án chung.
4. Cho phép camera khi quét bài. Đặt đủ bốn góc phiếu trong khung. Nếu quét trực tiếp không khả dụng, dùng Máy ảnh iPhone hoặc chọn một hay nhiều ảnh gốc. Chạm bài để kiểm tra ảnh và sửa câu.
5. Chọn Xuất Excel → Lưu vào Tệp. Cột C chứa ảnh họ tên ở dòng 4 trên mẫu phiếu hiện tại. Không dùng OCR. Nội dung viết bên ngoài vùng cắt có thể bị thiếu.

Ứng dụng xử lý ảnh và điểm trên thiết bị bằng JavaScript và IndexedDB. GitHub Pages chỉ phục vụ tệp ứng dụng. Xuất bảng điểm trước khi xóa dữ liệu web, gỡ ứng dụng hoặc bắt đầu đợt mới. Dung lượng lưu phụ thuộc thiết bị. Tệp Excel có thông tin cá nhân và không chứa toàn bộ ảnh phiếu.

## Mã nguồn

Web chứa bản cài qua Safari. Nhánh gh-pages phục vụ riêng nội dung của thư mục Web. Tăng tên cache trong sw.js khi thay đổi các tệp web. Ứng dụng Android nằm ở thư mục khác.

App/AppDelegate.swift và project.yml là dự án iOS đóng gói cùng giao diện bằng WKWebView, có trình chia sẻ tệp hệ thống. Trên macOS có Xcode và XcodeGen, chạy `xcodegen generate` trong thư mục ios, mở ChamPhieu.xcodeproj và chọn nhóm ký của bạn. Dự án Swift chưa được biên dịch trên máy Mac. Không có IPA đã ký trong kho.

## Phạm vi kiểm tra

Đã chạy bản web trong WebKit trên Windows ở kích thước 390 × 844, tắt máy chủ sau lần tải đầu, kiểm tra lưu và sửa đáp án, quét đáp án bằng khung hình mô phỏng và chấm 4 phiếu mẫu cục bộ. Bốn điểm trùng bảng đối chiếu. Đã mở lại Excel để xác minh 4 ảnh tên ở cột C. Chưa kiểm tra camera thật trên iPhone. Kiểm tra lại điểm trước khi sử dụng.
