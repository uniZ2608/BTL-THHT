from contextlib import asynccontextmanager
import re
import sqlite3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

try:
    from academic_service.init_db import DB_PATH, init_database
except ImportError:
    from init_db import DB_PATH, init_database

STUDENT_ID_RE = re.compile(r"^[A-Z0-9]{4,15}$")


def error_json(status_code: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "service": "academic",
            "error": error,
            "message": message,
        },
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not DB_PATH.exists():
        init_database()
    yield


app = FastAPI(title="Academic Service", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"service": "academic", "status": "ok"}


@app.get("/api/students/{student_id}")
def get_student(student_id: str):
    code = student_id.strip().upper()

    if not STUDENT_ID_RE.fullmatch(code):
        return error_json(
            400,
            "INVALID_STUDENT_ID",
            "Mã sinh viên không hợp lệ (cần 4–15 ký tự, chỉ gồm chữ cái A-Z và số 0-9).",
        )

    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT student_id, full_name, class_name, major,
                   faculty, academic_year, email, status
            FROM students
            WHERE student_id = ?
            """,
            (code,),
        ).fetchone()
    except sqlite3.Error:
        return error_json(
            500,
            "INTERNAL_SERVER_ERROR",
            "Lỗi truy vấn cơ sở dữ liệu học vụ.",
        )
    finally:
        if conn is not None:
            conn.close()

    if row is None:
        return error_json(
            404,
            "STUDENT_NOT_FOUND",
            f"Không tìm thấy sinh viên có mã '{code}'.",
        )

    return dict(row)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
