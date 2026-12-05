# Chủ đề 04 — Academic Service, Giao diện Portal & Môi trường chung 

Phần việc của Trương Công Chiến gồm:
- **Academic Service** (FastAPI + SQLite) chạy độc lập ở cổng `8001`.
- **Giao diện tĩnh Portal** (`frontend/index.html`, `frontend/style.css`) bàn giao cho Thành viên A gắn `app.js`.
- **Môi trường chung** (`requirements.txt`) dùng cho cả 3 dịch vụ trong nhóm: Portal (`8000`), Academic (`8001`) và Finance (`8002`).

---

## 1. Cấu trúc thư mục

```text
.
├── .gitignore
├── requirements.txt
├── README.md
├── academic_service/
│   ├── __init__.py
│   ├── init_db.py
│   ├── app.py
│   └── academic.db
├── docs/
│   └── report_member_B.md
├── frontend/
│   ├── index.html
│   └── style.css
└── tests/
    ├── academic_api.postman_collection.json
    ├── test_academic_api.py
    └── test_results.md
```

---

## 2. Cài đặt môi trường chung & chạy Academic Service

- **Yêu cầu:** Python **3.10+** (đã chạy thử trên Python `3.12.6`).
- `requirements.txt` gồm `fastapi`, `uvicorn`, `httpx` dùng chung cho cả 3 dịch vụ (Portal, Academic, Finance) để nhóm chỉ cần cài 1 môi trường duy nhất.

### Bước 1: Tạo và kích hoạt môi trường ảo `venv`

Windows (PowerShell):
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Windows (CMD):
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

macOS / Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Bước 2: Cài thư viện
```bash
pip install -r requirements.txt
```

### Bước 3: Khởi tạo dữ liệu mẫu (`academic.db`)
Chạy được nhiều lần (tự xóa bảng cũ và tạo lại 5 sinh viên `B24DCCC001`–`B24DCCC005`):
```bash
python academic_service/init_db.py
```
*(Nếu chưa chạy lệnh này, `app.py` cũng tự gọi `init_database()` khi khởi động nếu thiếu `academic.db`.)*

### Bước 4: Chạy Academic Service ở cổng `8001`
```bash
uvicorn academic_service.app:app --host 127.0.0.1 --port 8001 --reload
```
- Health check: `http://127.0.0.1:8001/health`
- Swagger docs: `http://127.0.0.1:8001/docs`

### Bước 5: Chạy kiểm thử
- **Bằng Postman:** Nhấn `Ctrl + O` -> chọn `tests/academic_api.postman_collection.json` -> vào collection bấm `...` -> **Run** để chạy đủ 6 ca `TC01`–`TC06`.
- **Bằng Python (không cần mở server riêng):**
  ```bash
  python tests/test_academic_api.py
  ```

---

## 3. Hợp đồng API (API Contract)

- Base URL: `http://127.0.0.1:8001`
- CORS: bật `allow_origins=["*"]`
- Quy tắc mã sinh viên: tự chuẩn hóa `strip().upper()`, kiểm tra regex `^[A-Z0-9]{4,15}$`, truy vấn SQLite tham số hóa (`WHERE student_id = ?`).

### `GET /health` -> `200 OK`
```json
{
  "service": "academic",
  "status": "ok"
}
```

### `GET /api/students/{student_id}`

**`200 OK` (Thành công — đủ 8 trường):**
```json
{
  "student_id": "B24DCCC001",
  "full_name": "Nguyễn Minh Anh",
  "class_name": "D24CQCC01-B",
  "major": "Công nghệ thông tin",
  "faculty": "Khoa Công nghệ thông tin",
  "academic_year": "2024-2028",
  "email": "anhnm.b24dccc001@student.edu.vn",
  "status": "Đang học"
}
```

**`400 Bad Request` (Sai ký tự hoặc độ dài không nằm trong 4–15):**
```json
{
  "service": "academic",
  "error": "INVALID_STUDENT_ID",
  "message": "Mã sinh viên không hợp lệ (cần 4–15 ký tự, chỉ gồm chữ cái A-Z và số 0-9)."
}
```

**`404 Not Found` (Không tồn tại sinh viên):**
```json
{
  "service": "academic",
  "error": "STUDENT_NOT_FOUND",
  "message": "Không tìm thấy sinh viên có mã 'B24DCCC999'."
}
```

**`500 Internal Server Error` (Lỗi SQLite nội bộ):**
```json
{
  "service": "academic",
  "error": "INTERNAL_SERVER_ERROR",
  "message": "Lỗi truy vấn cơ sở dữ liệu học vụ."
}
```

---

## 4. Hướng dẫn ghép nối cho Thành viên A (Portal cổng `8000` & `app.js`)

### 4.1. Bảng Hợp đồng HTML ID (`frontend/index.html`)

Dùng class `.hidden` (`display: none !important;`) để bật/tắt trạng thái. Các class màu nhãn có sẵn trong `style.css` cho `#st-status` và cột trạng thái học phí: `.badge-success`, `.badge-warning`, `.badge-danger`, `.badge-neutral`.

| Khối | ID | Thẻ | Mặc định `.hidden` | Cách `app.js` sử dụng |
|---|---|---|---|---|
| **Ô tra cứu** | `search-form` | `<form>` | Không | Lắng nghe `submit`, gọi `e.preventDefault()` |
| | `student-id-input` | `<input>` | Không | Đọc mã sinh viên người dùng nhập |
| | `search-btn` | `<button>` | Không | Có thể `disabled = true` khi đang tải |
| **Thông báo** | `loading-box` | `<div>` | **Có** | Hiện khi đang gọi `GET /api/student-overview/{id}` |
| | `error-box` | `<div>` | **Có** | Hiện khi lỗi 400 / 404 / 500 hoặc mất kết nối Portal |
| | `error-message` | `<p>` | Không | Gán `.textContent` nội dung lỗi |
| | `empty-box` | `<div>` | Không | Ẩn ngay khi người dùng bắt đầu tra cứu |
| **Sinh viên** | `result-section` | `<section>` | **Có** | Khung 2 cột chứa `student-card` và `finance-card` |
| | `student-card` | `<article>` | Không | Thẻ hồ sơ học vụ |
| | `st-id` | `<span>` | Không | `student.student_id` |
| | `st-name` | `<h3>` | Không | `student.full_name` |
| | `st-class` | `<dd>` | Không | `student.class_name` |
| | `st-major` | `<dd>` | Không | `student.major` |
| | `st-faculty` | `<dd>` | Không | `student.faculty` |
| | `st-year` | `<dd>` | Không | `student.academic_year` |
| | `st-email` | `<dd>` | Không | `student.email` |
| | `st-status` | `<span>` | Không | `student.status` |
| **Học phí** | `finance-card` | `<article>` | Không | Thẻ học phí & công nợ |
| | `finance-warning` | `<div>` | **Có** | Hiện khi Finance lỗi/timeout (ẩn `finance-content` để không hiện `0 đ`) |
| | `finance-warning-message` | `<p>` | Không | Gán thông báo lỗi dịch vụ Finance |
| | `finance-content` | `<div>` | Không | Hiện khi Finance trả `200 OK`; ẩn khi Finance lỗi |
| | `fin-total` | `<strong>` | Không | Tổng phải đóng (định dạng tiền VND) |
| | `fin-paid` | `<strong>` | Không | Đã đóng |
| | `fin-debt` | `<strong>` | Không | Còn nợ |
| | `fin-table-wrapper` | `<div>` | Không | Bọc bảng với `overflow-x: auto`; có thể ẩn khi không có khoản thu |
| | `fin-items-body` | `<tbody>` | Không | Render `<tr>` gồm 5 `<td>`: `Học kỳ`, `Khoản thu`, `Phải đóng`, `Đã đóng`, `Trạng thái` |
| | `fin-empty-msg` | `<p>` | **Có** | Hiện khi sinh viên hợp lệ nhưng danh sách khoản thu rỗng |

### 4.2. Đường dẫn tĩnh `style.css` và `app.js` khi chạy Portal cổng `8000`
`frontend/index.html` đang tham chiếu tương đối `href="style.css"` và `src="app.js"`. Thành viên A chọn 1 trong 2 cách cấu hình FastAPI:
1. **Cách khuyến nghị (không cần sửa `index.html`):** Đặt các route `/api/...` lên trước, sau đó mount `frontend/` tại gốc `/`:
   ```python
   from fastapi.staticfiles import StaticFiles
   app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
   ```
2. **Nếu mount tại `/static`:** Đổi 2 dòng trong `frontend/index.html` thành `/static/style.css` và `/static/app.js`.

---

## 5. Hướng dẫn đồng bộ cho Thành viên C (Finance cổng `8002` & Postman chung)

### 5.1. Danh sách 5 mã sinh viên mẫu cần khớp trong `finance.db`
Để khi tra cứu trên Portal hiển thị đồng bộ giữa Academic và Finance, Thành viên C dùng đúng 5 mã sau trong `finance.db`:

| Mã sinh viên | Họ tên (Academic) | Trạng thái học vụ | Kịch bản học phí gợi ý cho `finance.db` |
|---|---|---|---|
| `B24DCCC001` | Nguyễn Minh Anh | Đang học | Đã đóng đủ học phí (`debt = 0`) |
| `B24DCCC002` | Trần Quốc Bảo | Đang học | Đóng một phần (`paid > 0`, `debt > 0`) |
| `B24DCCC003` | Lê Thu Hà | Đang học | Chưa đóng (`paid = 0`, `debt = total`) |
| `B24DCCC004` | Phạm Đức Huy | Bảo lưu | Không có khoản học phí (`items = []`) |
| `B24DCCC005` | Vũ Khánh Linh | Đang học | Đã đóng đủ học phí |

### 5.2. Quy ước chung để tránh lệch khi ghép hệ thống
- **Chuẩn hóa & kiểm tra mã:** Finance nên dùng cùng quy tắc `student_id.strip().upper()` và regex `^[A-Z0-9]{4,15}$`.
- **Cấu trúc JSON lỗi thống nhất:** `{"service": "finance", "error": "...", "message": "..."}` với HTTP `400` (`INVALID_STUDENT_ID`), `404` hoặc `200` rỗng (tùy quy ước với A cho trường hợp chưa có khoản thu) và `500` (`INTERNAL_SERVER_ERROR`).
- **5 cột bảng chi tiết học phí trên UI:** `Học kỳ`, `Khoản thu`, `Phải đóng`, `Đã đóng`, `Trạng thái` (nếu Finance trả tên trường khác, báo cho A để map đúng khi render `#fin-items-body`).
- **Gộp Postman Collection:** Import file `tests/academic_api.postman_collection.json` (biến `base_url = http://127.0.0.1:8001`) vào folder Academic trong collection tổng của cả 3 dịch vụ.

---

Hướng dẫn phần Portal, hợp đồng Finance tạm thời và sơ đồ tích hợp: [docs/report_member_A.md](docs/report_member_A.md).
