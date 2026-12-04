# Kết quả kiểm thử Academic Service (Thành viên B)

- **Thời gian chạy:** `2026-12-04 18:13:30 +07:00`
- **Môi trường:** Python `3.12.6`, FastAPI `0.165.1`, `fastapi.testclient.TestClient(app)`
- **Cơ sở dữ liệu:** `academic_service/academic.db` (5 sinh viên mẫu: `B24DCCC001`–`B24DCCC005`)
- **Tổng kết:** **6/6 PASS**

---

## 1. Bảng tổng hợp (`TC01`–`TC06`)

| Mã ca | Mô tả | Endpoint | Mã HTTP kỳ vọng | Mã HTTP thực tế | Kết quả |
|---|---|---|---|---|---|
| `TC01` | Health Check — kiểm tra trạng thái dịch vụ | `GET /health` | `200` | `200 OK` | **PASS** |
| `TC02` | Tra cứu thành công (`B24DCCC001`, đủ 8 trường JSON) | `GET /api/students/B24DCCC001` | `200` | `200 OK` | **PASS** |
| `TC03` | Chuẩn hóa chữ thường (`b24dccc002` -> `B24DCCC002`) | `GET /api/students/b24dccc002` | `200` | `200 OK` | **PASS** |
| `TC04` | Không tìm thấy sinh viên (`B24DCCC999`) | `GET /api/students/B24DCCC999` | `404` | `404 Not Found` | **PASS** |
| `TC05` | Đầu vào chứa ký tự đặc biệt (`B24@001`) | `GET /api/students/B24@001` | `400` | `400 Bad Request` | **PASS** |
| `TC06` | Đầu vào quá ngắn, dưới 4 ký tự (`B24`) | `GET /api/students/B24` | `400` | `400 Bad Request` | **PASS** |

---

## 2. Chi tiết HTTP Request / Response thực tế

### TC01 — Health Check
**Request**
```http
GET http://testserver/health HTTP/1.1
```
**Response**
```http
HTTP/1.1 200 OK
content-type: application/json
content-length: 36
vary: Origin

{
  "service": "academic",
  "status": "ok"
}
```

### TC02 — Tra cứu thành công (`B24DCCC001`)
**Request**
```http
GET http://testserver/api/students/B24DCCC001 HTTP/1.1
```
**Response**
```http
HTTP/1.1 200 OK
content-type: application/json
content-length: 254
vary: Origin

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

### TC03 — Chuẩn hóa chữ thường (`b24dccc002` -> `B24DCCC002`)
**Request**
```http
GET http://testserver/api/students/b24dccc002 HTTP/1.1
```
**Response**
```http
HTTP/1.1 200 OK
content-type: application/json
content-length: 256
vary: Origin

{
  "student_id": "B24DCCC002",
  "full_name": "Trần Quốc Bảo",
  "class_name": "D24CQCC01-B",
  "major": "Công nghệ thông tin",
  "faculty": "Khoa Công nghệ thông tin",
  "academic_year": "2024-2028",
  "email": "baotq.b24dccc002@student.edu.vn",
  "status": "Đang học"
}
```

### TC04 — Không tìm thấy sinh viên (`B24DCCC999`)
**Request**
```http
GET http://testserver/api/students/B24DCCC999 HTTP/1.1
```
**Response**
```http
HTTP/1.1 404 Not Found
content-type: application/json
content-length: 114
vary: Origin

{
  "service": "academic",
  "error": "STUDENT_NOT_FOUND",
  "message": "Không tìm thấy sinh viên có mã 'B24DCCC999'."
}
```

### TC05 — Đầu vào sai ký tự (`B24@001`)
**Request**
```http
GET http://testserver/api/students/B24@001 HTTP/1.1
```
**Response**
```http
HTTP/1.1 400 Bad Request
content-type: application/json
content-length: 162
vary: Origin

{
  "service": "academic",
  "error": "INVALID_STUDENT_ID",
  "message": "Mã sinh viên không hợp lệ (cần 4–15 ký tự, chỉ gồm chữ cái A-Z và số 0-9)."
}
```

### TC06 — Đầu vào quá ngắn (`B24`)
**Request**
```http
GET http://testserver/api/students/B24 HTTP/1.1
```
**Response**
```http
HTTP/1.1 400 Bad Request
content-type: application/json
content-length: 162
vary: Origin

{
  "service": "academic",
  "error": "INVALID_STUDENT_ID",
  "message": "Mã sinh viên không hợp lệ (cần 4–15 ký tự, chỉ gồm chữ cái A-Z và số 0-9)."
}
```
