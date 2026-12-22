# Chấm Phiếu cho iPhone

[Mở bằng Safari](https://hna2810.github.io/cham-diem-trac-nghiem/)

## Cài từ Safari

1. Mở liên kết bằng Safari, chọn Chia sẻ → Thêm vào MH chính → Thêm.
2. Mở ứng dụng từ biểu tượng mới khi còn mạng. Chờ dòng “Sẵn sàng ngoại tuyến” rồi bắt đầu nhập đáp án. Mỗi lần cài hoặc trình duyệt có thể có vùng lưu trữ riêng.
3. Chọn **Tạo đề**. Chụp phiếu đáp án, chọn ảnh hoặc nhập theo bảng. Đặt tên đề, kiểm tra cả ba phần và bỏ trống câu không dùng. Nếu điền mã ba chữ số, ứng dụng chỉ nhận phiếu có mã trùng khớp. Kiểm tra mã tự điền khi chụp đáp án.
4. Chọn đề đã lưu ở đầu bảng điểm. Khi quét tự động, giữ đủ bốn góc trong khung khoảng 4 giây. Máy ưu tiên lần đọc có ít cảnh báo rồi chọn ảnh sắc nét hơn. Nếu kết quả thay đổi, ảnh mờ hoặc mất mốc, máy đếm lại. Nút **Chụp ngay** và nhập từ thư viện xử lý ngay.
5. Chọn **Ảnh đã chấm** để duyệt từng bài. Chạm ảnh để phóng to. Vòng xanh chỉ đáp án đúng. Dấu đỏ chỉ bài làm sai hoặc thiếu. Danh sách bên dưới ghi rõ từng ý Đúng/Sai, câu bỏ trống, tô nhiều và đáp án đúng. Chạm bài trong bảng điểm để xem phiếu gốc hoặc sửa kết quả. Sau khi lưu, ảnh và điểm phản ánh đáp án mới.
6. **Xuất Excel** chỉ xuất đề đang chọn. Cột C có ảnh họ tên, J có ảnh toàn phiếu đã đánh dấu, K có lỗi và đáp án, L có tên đề. Có thể kéo lớn ảnh trong Excel. Ảnh tên lấy từ dòng 4 của mẫu phiếu và không dùng OCR.

Ảnh và điểm lưu tại thiết bị trong IndexedDB. Dữ liệu bản cũ tự chuyển thành **Đợt chấm cũ** trong cùng trình duyệt và địa chỉ web. Mỗi đề có danh sách bài độc lập. Sửa đáp án chỉ tính lại bài thuộc đề đó. Mỗi số báo danh đầy đủ chỉ được ghi một lần trong mỗi đề. Nếu cần chấm lượt khác, hãy tạo đề có tên khác.

Xuất Excel trước khi xóa đề, xóa dữ liệu trình duyệt hay gỡ ứng dụng. Ảnh chiếm bộ nhớ máy và Excel có thông tin học sinh. Chỉ chia sẻ với người có quyền xem.

## Mã nguồn

Web chứa bản cài qua Safari. Nhánh gh-pages phục vụ riêng nội dung của thư mục Web. Tăng tên cache trong sw.js khi thay đổi các tệp web. Ứng dụng Android nằm ở thư mục khác.

App/AppDelegate.swift và project.yml là dự án iOS đóng gói cùng giao diện bằng WKWebView, có trình chia sẻ tệp hệ thống. Trên macOS có Xcode và XcodeGen, chạy `xcodegen generate` trong thư mục ios, mở ChamPhieu.xcodeproj và chọn nhóm ký của bạn. Dự án Swift chưa được biên dịch trên máy Mac. Không có IPA đã ký trong kho.

## Kiểm thử

Chạy `python tests/smoke.py` và `python tests/exams.py` với Playwright, WebKit, Chromium, Pillow và openpyxl. Bộ kiểm thử dùng phiếu giả lập để kiểm tra nâng cấp dữ liệu, nhiều đề, chấm từ ảnh thư viện, đánh dấu sai, tệp Excel và luồng quét video. Chưa thử camera iPhone thật.
