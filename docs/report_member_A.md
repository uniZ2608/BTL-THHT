# Thành viên A — Portal và tích hợp

## Phạm vi và kiến trúc

Portal cung cấp trang tra cứu và một API tổng hợp. Mã nguồn dựa trên nhánh `Chien` của B; dữ liệu Academic do Academic quản lý qua SQLite. Portal chỉ gọi HTTP API, không truy cập trực tiếp cơ sở dữ liệu. Finance do thành viên C xây dựng, và JSON Finance bên dưới là **đề xuất tạm thời**, chưa phải hợp đồng đã được C xác nhận.

```mermaid
sequenceDiagram
    actor U as Người dùng
    participant UI as Trình duyệt
    participant P as Portal :8000
    participant A as Academic :8001
    participant F as Finance :8002
    U->>UI: Nhập mã và tra cứu
    UI->>P: GET /api/student-overview/{student_id}
    P->>P: Chuẩn hóa và kiểm tra mã
    P->>A: GET /api/students/{student_id}
    alt Không tìm thấy hoặc Academic lỗi
        A-->>P: 404 / lỗi / timeout
        P-->>UI: 404 / 502 / 504
    else Có sinh viên
        A-->>P: 200 + JSON sinh viên
        P->>F: GET /api/students/{student_id}/tuition
        alt Finance hợp lệ
            F-->>P: 200 + JSON học phí
            P-->>UI: 200 + student + finance (available)
        else Finance lỗi / timeout / JSON bất thường
            F--xP: Lỗi
            P-->>UI: 200 + student + finance null (unavailable)
        end
    end
    UI-->>U: Hiển thị dữ liệu hoặc thông báo tương ứng
```

Portal gọi Academic trước để xác định sinh viên tồn tại; chỉ sau đó mới gọi Finance. Không sử dụng cơ chế lưu bản sao học phí. Thời gian chờ mặc định là 3 giây cho mỗi cuộc gọi; các địa chỉ có thể cấu hình bằng biến môi trường.

## Hợp đồng Portal

`GET /api/student-overview/{student_id}` chuẩn hóa mã bằng `strip().upper()`; hợp lệ nếu có 4–15 ký tự A–Z hoặc số. Chuẩn này được lấy từ mã Academic của B. Mã sai trả `400 INVALID_STUDENT_ID`, Academic trả 404 thì Portal trả `404 STUDENT_NOT_FOUND`. Academic quá thời gian chờ trả `504 ACADEMIC_TIMEOUT`; lỗi kết nối, phản hồi lỗi hoặc JSON Academic không hợp lệ trả `502 ACADEMIC_UNAVAILABLE`.

Khi Academic thành công:

```json
{
  "student": { "student_id": "B24DCCC001", "full_name": "Nguyễn Minh Anh", "class_name": "D24CQCC01-B", "major": "Công nghệ thông tin", "faculty": "Khoa Công nghệ thông tin", "academic_year": "2024-2028", "email": "anhnm.b24dccc001@student.edu.vn", "status": "Đang học" },
  "finance": { "student_id": "B24DCCC001", "total": 5000000, "paid": 2000000, "debt": 3000000, "items": [{ "semester": "HK1", "name": "Học phí", "amount": 5000000, "paid": 2000000, "status": "Đóng một phần" }] },
  "finance_status": "available",
  "finance_message": null
}
```

Khi Finance lỗi, timeout, HTTP khác 200 hoặc JSON không đúng hợp đồng tạm thời, Portal trả HTTP `200` với `student` còn nguyên, `finance: null`, `finance_status: "unavailable"` và `finance_message` có nội dung cảnh báo. Khi thực sự không có khoản học phí, JSON Finance tạm thời cần trả HTTP `200` cùng `items: []` và các tổng bằng 0; đây là dữ liệu rỗng hợp lệ, khác với lỗi. Số tiền dùng đơn vị đồng. Sau khi C công bố API, thống nhất lại trường và cách biểu diễn rỗng, rồi điều chỉnh phần kiểm tra tại `valid_finance()` nếu cần.

Portal xác nhận kiểu dữ liệu, mã sinh viên và các trường cần hiển thị. Quy tắc tính tiền và tính đúng của số liệu thuộc trách nhiệm Finance; Portal không tự tính thay hoặc mặc định lỗi là 0. Dữ liệu từ API được đưa vào DOM bằng `textContent`.

## Giao diện và kiểm thử

`frontend/app.js` kết nối các HTML ID do B cung cấp. Nó hiển thị trạng thái tải, lỗi, dữ liệu và rỗng; khi có yêu cầu mới, yêu cầu cũ được hủy và kiểm tra số thứ tự để phản hồi cũ không ghi đè kết quả mới. Finance lỗi sẽ ẩn toàn bộ số liệu học phí và hiển thị cảnh báo.

Kiểm thử Portal trong `tests/test_portal_api.py` sử dụng upstream mô phỏng, bao gồm mã hợp lệ/sai/không tồn tại, Academic timeout/lỗi, Finance tắt/timeout/trả JSON sai/trả 404, dữ liệu rỗng, địa chỉ cấu hình và phục vụ trang tĩnh. Kết quả kiểm thử mô phỏng không chứng minh Finance thật đã hoạt động. Cần chạy lại với API của C và ghi minh chứng Postman khi dịch vụ đó sẵn sàng.

## Chạy Portal và demo tạm thời

Tạo môi trường, cài thư viện và chạy Academic theo README của B. Mở các terminal tại thư mục gốc dự án (kích hoạt cùng môi trường ảo):

```bash
uvicorn academic_service.app:app --host 127.0.0.1 --port 8001
uvicorn portal_service.app:app --host 127.0.0.1 --port 8000
```

Truy cập `http://127.0.0.1:8000/`. Khi chưa có Finance, tra cứu `B24DCCC001` sẽ hiện sinh viên và cảnh báo học phí. Nếu muốn kiểm tra giao diện khi có học phí, chạy thêm **dịch vụ giả lập chỉ dành cho demo**:

```bash
uvicorn demo_finance_stub:app --app-dir tests --host 127.0.0.1 --port 8002
```

Thử `B24DCCC001` (đã đóng đủ), `B24DCCC002` (một phần), `B24DCCC003` (chưa đóng), `B24DCCC004` (không có khoản thu), `B24DCCC999` (không tồn tại), `B24@001` (sai định dạng). Dừng dịch vụ giả lập để thử lỗi kết nối. Tất cả số liệu Finance trên chỉ là giả lập, không đại diện dịch vụ của C.

Tùy chọn cấu hình trên Linux/macOS trước khi chạy Portal:

```bash
export ACADEMIC_BASE_URL=http://127.0.0.1:8001
export FINANCE_BASE_URL=http://127.0.0.1:8002
export API_TIMEOUT_SECONDS=3
uvicorn portal_service.app:app --host 127.0.0.1 --port 8000
```

Trên PowerShell dùng `$env:ACADEMIC_BASE_URL = "http://127.0.0.1:8001"` và tương tự với các biến khác. Thử trực tiếp trong Postman: `GET http://127.0.0.1:8000/api/student-overview/B24DCCC001`, sau đó thử mã sai và không tồn tại; dừng Finance và gửi lại mã hợp lệ để quan sát `finance_status`. C chạy bộ Postman tổng của nhóm.

Kiểm thử tự động (cần cài thêm `pytest`):

```bash
python -m pip install pytest
python -m pytest -q tests/test_portal_api.py
```

Nếu có Node.js, chạy thêm `node tests/test_portal_frontend.js` để kiểm tra phản hồi đến sai thứ tự và trạng thái hiển thị.
