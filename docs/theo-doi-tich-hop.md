# Theo dõi tích hợp — bản mô phỏng học thuật

Portal ghi lại tối đa 100 yêu cầu tra cứu gần đây trong `portal_service/integration_log.db` (tệp cục bộ không đưa vào Git). Trang theo dõi hiển thị 50 yêu cầu mới nhất. Mỗi yêu cầu có mã, thời gian UTC, mã sinh viên giả lập, mã HTTP của Portal và trạng thái, thời gian từng lần gọi Academic/Finance. Mã `X-Request-ID` được gửi tới hai dịch vụ; nhật ký tập trung hiện do Portal ghi nhận, không phải distributed tracing đầy đủ.

`GET /api/integration/health` gọi `/health` của hai dịch vụ để kiểm tra tại thời điểm yêu cầu. Phản hồi thành công không đảm bảo mọi chức năng nghiệp vụ hoạt động. `GET /api/integration/traces` trả lịch sử. Giao diện tự cập nhật lịch sử sau tra cứu và nút Cập nhật kiểm tra lại trạng thái.

Demo: chạy Academic ở 8001, Finance ở 8002 và Portal ở 8000 theo `docs/report_member_C.md`. Tra cứu `B24DCCC002`, mở Theo dõi tích hợp, chọn yêu cầu để xem các bước. Dừng Finance, tra cứu lại: kết quả vẫn có thông tin học vụ, học phí báo không khả dụng và chi tiết ghi Finance không kết nối được. Khởi động lại Finance và thử lại. Trường hợp mã bị giao diện từ chối không tạo yêu cầu đến Portal nên không có bản ghi.

Nhật ký chứa mã sinh viên giả lập, không chứa response hoặc thông tin học phí. Đây là môi trường thử nghiệm không có xác thực; không dùng dữ liệu cá nhân thật. Các dữ liệu log cũ vượt 100 mục được xóa tự động. Nếu không ghi được log, tra cứu vẫn tiếp tục và lỗi được ghi vào log máy chủ.

Giao diện tham khảo bố cục PTIT S-Link trong tài liệu https://giaovu.ptit.edu.vn/wp-content/uploads/sites/13/2024/11/HD-PHIEU-DKMH_BCS.pdf. Logo PTIT dùng bản biểu tượng từ https://ptit.edu.vn/wp-content/uploads/2024/12/cropped-ptit-logo-192x192.png. Đây là bản mô phỏng, không kết nối hệ thống S-Link thật.

Kiểm thử: `python -m unittest discover -s tests -p test_integration_monitor.py -v` và `node tests/test_portal_frontend.js`. Bộ unittest sử dụng SQLite tạm và mô phỏng hai API; không xóa dữ liệu sinh viên hoặc học phí của dự án.
