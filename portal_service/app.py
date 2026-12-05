"""Portal gateway: Academic is required, Finance may be unavailable."""
import math
import os
from pathlib import Path
import re
from urllib.parse import quote

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parent.parent
STUDENT_ID_RE = re.compile(r"^[A-Z0-9]{4,15}$")
STUDENT_FIELDS = ("student_id", "full_name", "class_name", "major", "faculty", "academic_year", "email", "status")

app = FastAPI(title="Student Portal", version="1.0.0")


def error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"service": "portal", "error": code, "message": message})


def number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def valid_student(data, student_id):
    return (isinstance(data, dict) and all(isinstance(data.get(k), str) for k in STUDENT_FIELDS)
            and data["student_id"] == student_id)


def valid_finance(data, student_id):
    if not isinstance(data, dict) or data.get("student_id") != student_id:
        return False
    if not all(number(data.get(k)) for k in ("total", "paid", "debt")) or not isinstance(data.get("items"), list):
        return False
    return all(isinstance(item, dict) and all(isinstance(item.get(k), str) for k in ("semester", "name", "status"))
               and all(number(item.get(k)) for k in ("amount", "paid")) for item in data["items"])


async def get_json(client, url):
    try:
        response = await client.get(url)
    except httpx.TimeoutException:
        return None, "timeout", None
    except httpx.RequestError:
        return None, "unavailable", None
    if response.status_code != 200:
        return None, "http_error", response.status_code
    try:
        return response.json(), None, None
    except ValueError:
        return None, "invalid_response", None


@app.get("/api/student-overview/{student_id}")
async def student_overview(student_id: str, request: Request):
    code = student_id.strip().upper()
    if not STUDENT_ID_RE.fullmatch(code):
        return error(400, "INVALID_STUDENT_ID", "Mã sinh viên cần 4–15 ký tự, chỉ gồm chữ cái A-Z và số 0-9.")

    academic_url = os.getenv("ACADEMIC_BASE_URL", "http://127.0.0.1:8001").rstrip("/")
    finance_url = os.getenv("FINANCE_BASE_URL", "http://127.0.0.1:8002").rstrip("/")
    try:
        timeout = float(os.getenv("API_TIMEOUT_SECONDS", "3"))
        if not math.isfinite(timeout) or timeout <= 0:
            raise ValueError
    except ValueError:
        return error(500, "INVALID_CONFIGURATION", "Cấu hình thời gian chờ API không hợp lệ.")

    # Tests may provide an HTTPX transport; normal operation uses real HTTP requests.
    transport = getattr(request.app.state, "http_transport", None)
    async with httpx.AsyncClient(timeout=timeout, transport=transport, follow_redirects=False) as client:
        student, failure, status = await get_json(client, f"{academic_url}/api/students/{quote(code, safe='')}")
        if status == 404:
            return error(404, "STUDENT_NOT_FOUND", f"Không tìm thấy sinh viên có mã '{code}'.")
        if failure == "timeout":
            return error(504, "ACADEMIC_TIMEOUT", "Dịch vụ học vụ phản hồi quá thời gian cho phép.")
        if failure or not valid_student(student, code):
            return error(502, "ACADEMIC_UNAVAILABLE", "Không thể lấy thông tin học vụ. Vui lòng thử lại sau.")

        finance, failure, _ = await get_json(client, f"{finance_url}/api/students/{quote(code, safe='')}/tuition")
        if failure or not valid_finance(finance, code):
            return {"student": student, "finance": None, "finance_status": "unavailable",
                    "finance_message": "Chưa lấy được thông tin học phí. Vui lòng thử lại sau."}
        return {"student": student, "finance": finance, "finance_status": "available", "finance_message": None}


# Register the API before the catch-all static application.
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
