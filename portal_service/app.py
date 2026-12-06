"""Portal gateway: Academic is required, Finance may be unavailable."""
import math
import os
import json
import logging
import sqlite3
import time
import uuid
from contextvars import ContextVar
from contextlib import closing
from datetime import datetime, timezone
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
TRACE = ContextVar("integration_trace", default=None)
logger = logging.getLogger(__name__)


def log_path():
    return os.getenv("INTEGRATION_LOG_DB", str(ROOT / "portal_service" / "integration_log.db"))


def save_trace(trace):
    try:
        with closing(sqlite3.connect(log_path(), timeout=2)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS traces (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, data TEXT NOT NULL)")
            db.execute("INSERT INTO traces VALUES (?, ?, ?)", (trace["id"], trace["created_at"], json.dumps(trace, ensure_ascii=False)))
            db.execute("DELETE FROM traces WHERE id NOT IN (SELECT id FROM traces ORDER BY rowid DESC LIMIT 100)")
    except (sqlite3.Error, OSError):
        logger.exception("Không thể lưu nhật ký tích hợp")


@app.middleware("http")
async def record_integration(request: Request, call_next):
    if not request.url.path.startswith("/api/student-overview/"):
        return await call_next(request)
    trace = {"id": uuid.uuid4().hex, "created_at": datetime.now(timezone.utc).isoformat(),
             "student_id": request.url.path.rsplit("/", 1)[-1], "steps": []}
    token = TRACE.set(trace)
    started = time.perf_counter()
    try:
        response = await call_next(request)
        trace["portal_status"] = response.status_code
        response.headers["X-Request-ID"] = trace["id"]
        return response
    finally:
        trace["duration_ms"] = round((time.perf_counter() - started) * 1000, 1)
        trace.setdefault("portal_status", 500)
        save_trace(trace)
        TRACE.reset(token)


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


async def get_json(client, url, service):
    started = time.perf_counter()
    status = None
    failure = None
    try:
        trace = TRACE.get()
        headers = {"X-Request-ID": trace["id"]} if trace else {}
        response = await client.get(url, headers=headers)
    except httpx.TimeoutException:
        failure = "timeout"
    except httpx.RequestError:
        failure = "unavailable"
    else:
        status = response.status_code
        if status != 200:
            failure = "http_error"
        else:
            try:
                data = response.json()
            except ValueError:
                failure = "invalid_response"
    trace = TRACE.get()
    if trace is not None:
        trace["steps"].append({"service": service, "status": status, "failure": failure,
                               "duration_ms": round((time.perf_counter() - started) * 1000, 1)})
    return (None if failure else data), failure, status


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
        student, failure, status = await get_json(client, f"{academic_url}/api/students/{quote(code, safe='')}", "academic")
        if status == 404:
            return error(404, "STUDENT_NOT_FOUND", f"Không tìm thấy sinh viên có mã '{code}'.")
        if failure == "timeout":
            return error(504, "ACADEMIC_TIMEOUT", "Dịch vụ học vụ phản hồi quá thời gian cho phép.")
        if failure or not valid_student(student, code):
            if not failure and TRACE.get() and TRACE.get()["steps"]:
                TRACE.get()["steps"][-1]["failure"] = "invalid_contract"
            return error(502, "ACADEMIC_UNAVAILABLE", "Không thể lấy thông tin học vụ. Vui lòng thử lại sau.")

        finance, failure, _ = await get_json(client, f"{finance_url}/api/students/{quote(code, safe='')}/tuition", "finance")
        if failure or not valid_finance(finance, code):
            if not failure and TRACE.get() and TRACE.get()["steps"]:
                TRACE.get()["steps"][-1]["failure"] = "invalid_contract"
            return {"student": student, "finance": None, "finance_status": "unavailable",
                    "finance_message": "Chưa lấy được thông tin học phí. Vui lòng thử lại sau."}
        return {"student": student, "finance": finance, "finance_status": "available", "finance_message": None}


@app.get("/api/integration/traces")
def integration_traces():
    try:
        with closing(sqlite3.connect(log_path(), timeout=2)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS traces (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, data TEXT NOT NULL)")
            rows = db.execute("SELECT data FROM traces ORDER BY rowid DESC LIMIT 50").fetchall()
        return {"traces": [json.loads(row[0]) for row in rows]}
    except (sqlite3.Error, OSError):
        return error(503, "LOG_UNAVAILABLE", "Không thể đọc nhật ký tích hợp.")


@app.get("/api/integration/health")
async def integration_health(request: Request):
    result = {}
    transport = getattr(request.app.state, "http_transport", None)
    async with httpx.AsyncClient(timeout=2, transport=transport) as client:
        for name, env, default in (("academic", "ACADEMIC_BASE_URL", "http://127.0.0.1:8001"),
                                   ("finance", "FINANCE_BASE_URL", "http://127.0.0.1:8002")):
            started = time.perf_counter()
            try:
                response = await client.get(os.getenv(env, default).rstrip("/") + "/health")
                result[name] = {"available": response.status_code == 200, "http_status": response.status_code}
            except httpx.RequestError:
                result[name] = {"available": False, "http_status": None}
            result[name]["duration_ms"] = round((time.perf_counter() - started) * 1000, 1)
    return {"checked_at": datetime.now(timezone.utc).isoformat(), "services": result}


# Register the API before the catch-all static application.
app.mount("/", StaticFiles(directory=ROOT / "frontend", html=True), name="frontend")
