# Phần báo cáo của Nguyễn Cường Tráng — Thành viên C: Finance và kiểm thử toàn hệ thống

**Chủ đề:** 04 — Tích hợp ứng dụng thông qua REST API và cổng thông tin Portal  
**Phạm vi phụ trách:** Xây dựng dịch vụ Finance API (`finance_service` — cổng `8002`), thiết kế cơ sở dữ liệu `finance.db`, xử lý nghiệp vụ học phí, tổng hợp bộ Postman Collection cho cả 3 dịch vụ và tổ chức kiểm thử toàn hệ thống.

---

## 1. Thiết kế dữ liệu Finance (`finance_service/finance.db`)

Cơ sở dữ liệu SQLite được khởi tạo bằng `finance_service/init_db.py`, gồm 2 bảng tách biệt để phân biệt rõ **sinh viên hợp lệ nhưng không phát sinh khoản thu** với **mã sinh viên không tồn tại**:

### 1.1. Cấu trúc bảng
- **`student_accounts`**: Lưu danh sách hồ sơ tài chính sinh viên (`student_id TEXT PRIMARY KEY`, `note TEXT NOT NULL`).
- **`tuition_items`**: Lưu chi tiết từng khoản thu của sinh viên:
  - `id`: `INTEGER PRIMARY KEY AUTOINCREMENT`
  - `student_id`: `TEXT NOT NULL` (khóa ngoại tham chiếu `student_accounts`)
  - `semester`: `TEXT NOT NULL` (học kỳ phát sinh)
  - `name`: `TEXT NOT NULL` (tên khoản thu)
  - `amount`: `INTEGER NOT NULL CHECK (amount >= 0)` (số tiền phải đóng, đơn vị VNĐ)
  - `paid`: `INTEGER NOT NULL CHECK (paid >= 0 AND paid <= amount)` (số tiền đã đóng, đơn vị VNĐ)

### 1.2. Dữ liệu mẫu đồng bộ với Academic Service

| Mã sinh viên | Kịch bản kiểm thử | Phải đóng (`total`) | Đã đóng (`paid`) | Còn nợ (`debt`) | Số khoản thu |
|---|---|---:|---:|---:|---:|
| `B24DCCC001` | Đã đóng đủ | 17.500.000 | 17.500.000 | 0 | 2 |
| `B24DCCC002` | Đóng một phần | 17.500.000 | 12.500.000 | 5.000.000 | 2 |
| `B24DCCC003` | Chưa đóng | 16.500.000 | 0 | 16.500.000 | 2 |
| `B24DCCC004` | Không có khoản học phí (Bảo lưu) | 0 | 0 | 0 | 0 (`items: []`) |
| `B24DCCC005` | Đã đóng đủ (nhiều loại phí) | 8.880.000 | 8.880.000 | 0 | 2 |

---

## 2. Quy tắc tính học phí và xử lý lỗi tại Finance API

Endpoint chính: `GET /api/students/{student_id}/tuition` (chạy độc lập tại cổng `8002`, kèm `GET /health`).

1. **Chuẩn hóa & kiểm tra đầu vào:** `student_id` được `strip().upper()` và kiểm tra bằng biểu thức chính quy `^[A-Z0-9]{4,15}$`. Nếu sai định dạng trả ngay `400 Bad Request` (`INVALID_STUDENT_ID`).
2. **Kiểm tra sự tồn tại:** Nếu mã không có trong `student_accounts`, trả `404 Not Found` (`STUDENT_NOT_FOUND`).
3. **Quy tắc tính toán số tiền và trạng thái:**
   - Trạng thái từng khoản (`status`): `paid >= amount` → `"Đã đóng đủ"`; `0 < paid < amount` → `"Đóng một phần"`; `paid == 0` → `"Chưa đóng"`.
   - Tổng hợp toàn hồ sơ: `total = sum(amount)`, `paid = sum(paid)`, `debt = total - paid`.
4. **Phân biệt không có khoản học phí với lỗi dịch vụ:**
   - Với `B24DCCC004` (có hồ sơ nhưng không có bản ghi trong `tuition_items`), Finance API trả về `200 OK` cùng `{"student_id": "B24DCCC004", "total": 0, "paid": 0, "debt": 0, "items": []}`.
   - Nhờ đó, Portal nhận diện `finance_status = "available"` và hiển thị thông báo sinh viên không có khoản thu, hoàn toàn tách biệt với trường hợp Finance bị tắt/lỗi kết nối (`finance_status = "unavailable"`, hiển thị cảnh báo chưa lấy được học phí thay vì hiển thị `0 đ`).

---

## 3. Ma trận kiểm thử toàn hệ thống (Bảng ca kiểm thử)

| Mã TC | Dịch vụ đích | Đầu vào (`student_id`) | Thao tác thực hiện | Kết quả mong đợi | Kết quả |
|---|---|---|---|---|---|
| **TC-01** | Academic (`8001`) | `B24DCCC001` | `GET /api/students/B24DCCC001` (3 dịch vụ đang bật) | `200 OK`, trả JSON thông tin Nguyễn Minh Anh | Đạt |
| **TC-02** | Academic (`8001`) | `B24@001` | `GET /api/students/B24@001` | `400 Bad Request`, `error: "INVALID_STUDENT_ID"` | Đạt |
| **TC-03** | Academic (`8001`) | `B24DCCC999` | `GET /api/students/B24DCCC999` | `404 Not Found`, `error: "STUDENT_NOT_FOUND"` | Đạt |
| **TC-04** | Finance (`8002`) | `B24DCCC001` | `GET /api/students/B24DCCC001/tuition` | `200 OK`, `total=17500000`, `paid=17500000`, `debt=0` | Đạt |
| **TC-05** | Finance (`8002`) | `B24DCCC002` | `GET /api/students/B24DCCC002/tuition` | `200 OK`, `total=17500000`, `paid=12500000`, `debt=5000000` | Đạt |
| **TC-06** | Finance (`8002`) | `B24DCCC003` | `GET /api/students/B24DCCC003/tuition` | `200 OK`, `total=16500000`, `paid=0`, `debt=16500000` | Đạt |
| **TC-07** | Finance (`8002`) | `B24DCCC004` | `GET /api/students/B24DCCC004/tuition` | `200 OK`, `total=0`, `paid=0`, `debt=0`, `items=[]` | Đạt |
| **TC-08** | Finance (`8002`) | `B24@001` | `GET /api/students/B24@001/tuition` | `400 Bad Request`, `error: "INVALID_STUDENT_ID"` | Đạt |
| **TC-09** | Finance (`8002`) | `B24DCCC999` | `GET /api/students/B24DCCC999/tuition` | `404 Not Found`, `error: "STUDENT_NOT_FOUND"` | Đạt |
| **TC-10** | Portal (`8000`) | `B24DCCC002` | Tra cứu trên giao diện web / `GET /api/student-overview/B24DCCC002` | `200 OK`, hiển thị đủ thẻ sinh viên + bảng học phí còn nợ `5.000.000 đ` | Đạt |
| **TC-11** | Portal (`8000`) | `B24DCCC004` | Tra cứu `B24DCCC004` khi cả 3 dịch vụ bật | `200 OK`, `finance_status="available"`, giao diện báo không có khoản học phí | Đạt |
| **TC-12** | Portal (`8000`) | `B24@001` / `B24DCCC999` | Nhập mã sai định dạng và mã không tồn tại trên Portal | Trả `400` / `404`, giao diện hiển thị đúng thông báo lỗi | Đạt |
| **TC-13** | Portal (`8000`) | `B24DCCC001` | **Tắt `finance_service` (cổng `8002`)**, sau đó tra cứu `B24DCCC001` | `200 OK`, vẫn hiện thông tin sinh viên, `finance_status="unavailable"`, cảnh báo chưa lấy được học phí (không hiện `0 đ`) | Đạt |
| **TC-14** | Portal (`8000`) | `B24DCCC001` | **Tắt `academic_service` (cổng `8001`)**, sau đó tra cứu `B24DCCC001` | Portal trả mã lỗi `503`/`504`, báo dịch vụ học vụ tạm thời không khả dụng | Đạt |

---

## 4. Hướng dẫn chạy toàn hệ thống & nhận xét

### 4.1. Khởi chạy đồng thời 3 dịch vụ (mở 3 cửa sổ Terminal tại thư mục gốc)
- **Terminal 1 (Academic — cổng 8001):**
  ```bash
  python -m uvicorn academic_service.app:app --host 127.0.0.1 --port 8001
  ```
- **Terminal 2 (Finance — cổng 8002):**
  ```bash
  python -m uvicorn finance_service.app:app --host 127.0.0.1 --port 8002
  ```
- **Terminal 3 (Portal — cổng 8000):**
  ```bash
  python -m uvicorn portal_service.app:app --host 127.0.0.1 --port 8000
  ```

### 4.2. Chạy kiểm thử tự động và Postman
- Chạy unit test Finance API: `python -m unittest tests/test_finance_api.py -v`
- Mở **Postman** → chọn **Import** → chọn file `tests/postman_collection.json` để chạy toàn bộ request của cả 3 ứng dụng.

### 4.3. Nhận xét
- Kiến trúc tích hợp qua REST API giúp tách biệt hoàn toàn CSDL `academic.db` và `finance.db`; Portal đóng vai trò cổng tổng hợp (Gateway/Aggregator) mà không truy cập trực tiếp SQLite của từng dịch vụ.
- Cơ chế suy giảm có kiểm soát (graceful degradation) hoạt động đúng yêu cầu: khi dịch vụ Finance ngừng phản hồi, người dùng vẫn tra cứu được thông tin học vụ và không bị hiểu nhầm học phí bằng `0`.

---

## 5. Minh chứng kiểm thử thực tế

### 5.1. Giao diện Web Portal (`http://127.0.0.1:8000`)
- **Sinh viên đóng một phần học phí (`B24DCCC002`):**
  ![Portal - Đóng một phần](evidence/portal_partial_paid.png)
- **Sinh viên không có khoản học phí (`B24DCCC004`):**
  ![Portal - Không có học phí](evidence/portal_empty_tuition.png)
- **Khi tắt dịch vụ Finance cổng 8002 (`B24DCCC001`):**
  ![Portal - Tắt Finance](evidence/portal_finance_down.png)

### 5.2. Kiểm thử API trên Postman
- **Finance API — Đóng một phần (`200 OK` - `B24DCCC002`):**
  ![Postman FN 200 Partial](evidence/postman_fn_200_partial.png)
- **Finance API — Không phát sinh khoản thu (`200 OK` - `B24DCCC004`):**
  ![Postman FN 200 Empty](evidence/postman_fn_200_empty.png)
- **Finance API — Mã sinh viên sai định dạng (`400 Bad Request` - `B24@001`):**
  ![Postman FN 400](evidence/postman_fn_400.png)
- **Finance API — Sinh viên không tồn tại (`404 Not Found` - `B24DCCC999`):**
  ![Postman FN 404](evidence/postman_fn_404.png)
- **Portal API — Tổng hợp thành công khi đủ 3 dịch vụ (`200 OK` - `B24DCCC001`):**
  ![Postman Portal 200](evidence/postman_portal_200.png)
- **Portal API — Tổng hợp khi tắt Finance cổng 8002 (`finance_status: unavailable`):**
  ![Postman Portal Finance Down](evidence/postman_portal_finance_down.png)