# Phần báo cáo của Trương Công Chiến — Chủ đề 04

**Chủ đề:** Tích hợp ứng dụng thông qua REST API và cổng thông tin Portal  
**Phạm vi phụ trách:** Bài toán, kiến thức nền tảng REST/HTTP/JSON, dịch vụ Academic (`academic_service` — cổng `8001`), dữ liệu SQLite, giao diện tĩnh HTML/CSS Portal và hướng dẫn môi trường chung.

---

## 1. Bài toán và mô hình kiến trúc

Hệ thống tra cứu thông tin sinh viên gồm 3 thành phần chạy tách biệt trên 3 cổng:
- **Portal (`8000` — Nguyễn Huy Phước):** Phục vụ trang web tra cứu và cung cấp `GET /api/student-overview/{student_id}` để gọi sang Academic và Finance rồi trả dữ liệu tổng hợp về trình duyệt.
- **Academic (`8001` — Trương Công Chiến):** Quản lý dữ liệu học vụ (`academic.db`), cung cấp `GET /health` và `GET /api/students/{student_id}`.
- **Finance (`8002` — Nguyễn Cường Tráng):** Quản lý dữ liệu học phí (`finance.db`), cung cấp `GET /api/students/{student_id}/tuition`.

### Luồng xử lý yêu cầu (Request Flow)

```mermaid
sequenceDiagram
    actor User as Người dùng
    participant UI as Portal UI (HTML/CSS - B, app.js - A)
    participant Portal as Portal API (:8000 - A)
    participant Academic as Academic API (:8001 - B)
    participant Finance as Finance API (:8002 - C)

    User->>UI: Nhập mã B24DCCC001 và bấm Tra cứu
    UI->>Portal: GET /api/student-overview/B24DCCC001
    Portal->>Academic: GET /api/students/B24DCCC001
    Academic-->>Portal: 200 OK (JSON 8 trường sinh viên)
    Portal->>Finance: GET /api/students/B24DCCC001/tuition
    alt Finance hoạt động bình thường
        Finance-->>Portal: 200 OK (JSON tổng tiền & danh sách khoản thu)
        Portal-->>UI: 200 OK (Dữ liệu sinh viên + học phí)
        UI-->>User: Hiển thị student-card và finance-content
    else Finance tắt / timeout / lỗi
        Finance--xPortal: Lỗi kết nối / Timeout / 5xx
        Portal-->>UI: 200 OK (Dữ liệu sinh viên + trạng thái lỗi Finance)
        UI-->>User: Hiện student-card và finance-warning (không hiện 0 đ)
    end
```

---

## 2. Kiến thức nền tảng

### 2.1. Application Interface Integration
Tích hợp qua giao diện ứng dụng (**Application Interface Integration**) là cách kết nối các phần mềm độc lập thông qua **API** đã thống nhất trước, thay vì cho phép một ứng dụng mở thẳng cơ sở dữ liệu của ứng dụng khác. Mỗi dịch vụ tự quản lý bảng dữ liệu, kiểm tra đầu vào và quy tắc nghiệp vụ của mình.

### 2.2. REST API, JSON, HTTP Methods, Endpoint, Request/Response và Mã trạng thái HTTP
- **REST API:** Phong cách thiết kế API trên nền HTTP, xem mỗi đối tượng nghiệp vụ là một tài nguyên định danh qua URL và giao tiếp phi trạng thái (stateless).
- **Endpoint:** Địa chỉ cụ thể kèm phương thức HTTP để truy cập tài nguyên. Hệ thống có 3 endpoint nghiệp vụ chính:
  - `GET /api/students/{student_id}` (Academic — cổng `8001`)
  - `GET /api/students/{student_id}/tuition` (Finance — cổng `8002`)
  - `GET /api/student-overview/{student_id}` (Portal — cổng `8000`)
- **HTTP Methods:** Chỉ định thao tác (`GET` đọc, `POST` thêm, `PUT`/`PATCH` sửa, `DELETE` xóa). Các API tra cứu dùng `GET` vì không làm thay đổi dữ liệu.
- **JSON:** Định dạng dữ liệu dạng văn bản cặp khóa–giá trị (`Content-Type: application/json`), gọn nhẹ và dễ đọc ở cả Python backend lẫn JavaScript frontend.
- **Request / Response:** Request gồm dòng yêu cầu (`GET /api/students/B24DCCC001 HTTP/1.1`) và Header; Response gồm dòng trạng thái (`HTTP/1.1 200 OK`), Header và Body JSON.
- **Mã trạng thái HTTP:**
  - `200 OK`: Tra cứu thành công.
  - `400 Bad Request`: Mã sinh viên sai định dạng (`INVALID_STUDENT_ID`).
  - `404 Not Found`: Mã hợp lệ nhưng không có trong CSDL (`STUDENT_NOT_FOUND`).
  - `500 Internal Server Error`: Lỗi phía máy chủ / lỗi truy vấn SQLite (`INTERNAL_SERVER_ERROR`).
  - `502` / `503` / `504`: Dùng ở lớp Portal khi dịch vụ hạ nguồn không phản hồi hoặc quá thời gian chờ.

### 2.3. Phân biệt tích hợp qua API, truy cập trực tiếp CSDL và tích hợp hiển thị tại Portal

| Tiêu chí | Tích hợp qua REST API | Truy cập trực tiếp CSDL | Tích hợp hiển thị tại Portal |
|---|---|---|---|
| **Cách thức** | Gọi HTTP Request theo hợp đồng API và nhận JSON. | Kết nối thẳng tới file/server DB của hệ thống khác bằng SQL. | Portal gọi API từ nhiều nguồn và gộp hiển thị trên cùng 1 giao diện web. |
| **Độ phụ thuộc** | Thấp — đổi cấu trúc bảng bên trong không ảnh hưởng bên gọi nếu giữ nguyên JSON. | Rất cao — đổi tên cột/bảng là lỗi ngay hệ thống khác. | Phụ thuộc vào hợp đồng API của các dịch vụ con. |
| **Kiểm soát nghiệp vụ** | Tập trung tại chủ sở hữu dịch vụ (kiểm tra đầu vào, xử lý lỗi thống nhất). | Dễ bỏ qua quy tắc kiểm tra dữ liệu, khó phân quyền. | Hỗ trợ hiển thị từng phần (ví dụ tắt Finance vẫn xem được thông tin sinh viên). |
| **Áp dụng trong bài** | Portal (`8000`) gọi sang Academic (`8001`) và Finance (`8002`). | Không dùng (Portal không đọc trực tiếp `academic.db` hay `finance.db`). | Giao diện `frontend/index.html` gom thẻ sinh viên và thẻ học phí vào một màn hình. |

---

## 3. Thiết kế dữ liệu và dịch vụ Academic

### 3.1. Bảng `students` (`academic_service/academic.db`)
Khởi tạo bằng `academic_service/init_db.py` (dùng `DROP TABLE IF EXISTS students` để chạy lại được nhiều lần). Khi `app.py` khởi động, nếu chưa có `academic.db` thì hệ thống tự gọi `init_database()`.

| Cột | Kiểu | Ràng buộc | Mô tả |
|---|---|---|---|
| `student_id` | `TEXT` | `PRIMARY KEY` | Mã sinh viên (`B24DCCC001`–`B24DCCC005`) |
| `full_name` | `TEXT` | `NOT NULL` | Họ và tên |
| `class_name` | `TEXT` | `NOT NULL` | Lớp hành chính |
| `major` | `TEXT` | `NOT NULL` | Ngành đào tạo |
| `faculty` | `TEXT` | `NOT NULL` | Khoa quản lý |
| `academic_year` | `TEXT` | `NOT NULL` | Khóa học |
| `email` | `TEXT` | `NOT NULL` | Email sinh viên |
| `status` | `TEXT` | `NOT NULL` | Trạng thái học tập (`Đang học`, `Bảo lưu`) |

### 3.2. Dữ liệu mẫu (5 sinh viên đồng bộ với Finance)

| Mã sinh viên | Họ tên | Lớp | Ngành | Trạng thái | Kịch bản ghép Finance (C) |
|---|---|---|---|---|---|
| `B24DCCC001` | Nguyễn Minh Anh | `D24CQCC01-B` | Công nghệ thông tin | Đang học | Đã đóng đủ |
| `B24DCCC002` | Trần Quốc Bảo | `D24CQCC01-B` | Công nghệ thông tin | Đang học | Đóng một phần |
| `B24DCCC003` | Lê Thu Hà | `D24CQCC02-B` | Kỹ thuật phần mềm | Đang học | Chưa đóng |
| `B24DCCC004` | Phạm Đức Huy | `D24CQCC02-B` | An toàn thông tin | Bảo lưu | Không có khoản học phí |
| `B24DCCC005` | Vũ Khánh Linh | `D24CQCC01-B` | Hệ thống thông tin | Đang học | Đã đóng đủ |

### 3.3. Xử lý đầu vào & lỗi trong `academic_service/app.py`
- Chuẩn hóa mã đầu vào bằng `student_id.strip().upper()`.
- Kiểm tra định dạng bằng regex `^[A-Z0-9]{4,15}$`; không đạt trả `400 INVALID_STUDENT_ID`.
- Truy vấn SQLite bằng câu lệnh tham số hóa (`WHERE student_id = ?`) chống SQL Injection.
- Không tìm thấy bản ghi trả `404 STUDENT_NOT_FOUND`; lỗi SQLite trả `500 INTERNAL_SERVER_ERROR`.
- Bật CORS `allow_origins=["*"]`.

---

## 4. Thiết kế giao diện Portal (HTML/CSS)

- Giao diện gồm `frontend/index.html` và `frontend/style.css`, không chứa logic JS gọi API mà gắn sẵn `<script src="app.js"></script>` để Thành viên A viết phần tương tác.
- Chia rõ 4 khối chức năng với **27 HTML ID** thống nhất trong `README.md`:
  1. Ô tra cứu (`#search-form`, `#student-id-input`, `#search-btn`).
  2. Khối thông báo trạng thái dùng `.hidden` (`#loading-box`, `#error-box`, `#error-message`, `#empty-box`).
  3. Khối thông tin sinh viên (`#result-section`, `#student-card`, `#st-id`..`#st-status`).
  4. Khối học phí (`#finance-card`, `#finance-warning`, `#finance-warning-message`, `#finance-content`, `#fin-total`, `#fin-paid`, `#fin-debt`, `#fin-table-wrapper`, `#fin-items-body`, `#fin-empty-msg`) — tách riêng hộp cảnh báo lỗi Finance khỏi phần số liệu để tránh hiển thị nhầm học phí bằng `0 đ`.
- Responsive: hiển thị 2 cột trên laptop (`> 880px`), tự chuyển sang 1 cột trên điện thoại (`<= 880px` và `<= 600px`), bảng học phí bọc trong `#fin-table-wrapper` có `overflow-x: auto` để cuộn ngang không tràn màn hình.

---

## 5. Hướng dẫn môi trường và kết quả kiểm thử

- Hướng dẫn tạo `venv`, cài `requirements.txt` (Python `3.10+`, dùng chung cho 3 dịch vụ) và khởi chạy xem chi tiết trong `README.md`.
- Kiểm thử độc lập bằng Postman (`tests/academic_api.postman_collection.json`) và script Python (`tests/test_academic_api.py`): đạt **6/6 PASS** (`TC01`–`TC06`), chi tiết Request/Response lưu tại `tests/test_results.md`.
