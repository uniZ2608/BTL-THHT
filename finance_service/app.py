from contextlib import asynccontextmanager
import re
import sqlite3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

try:
    from finance_service.init_db import DB_PATH, init_database
except ImportError:
    from init_db import DB_PATH, init_database

STUDENT_ID_RE = re.compile(r"^[A-Z0-9]{4,15}$")


def error_json(status_code: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "service": "finance",
            "error": error,
            "message": message,
        },
    )


def compute_item_status(amount: int, paid: int) -> str:
    if amount == 0 or paid >= amount:
        return "Đã đóng đủ"
    if paid > 0:
        return "Đóng một phần"
    return "Chưa đóng"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not DB_PATH.exists():
        init_database()
    yield


app = FastAPI(title="Finance Service", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"service": "finance", "status": "ok"}


@app.get("/api/students/{student_id}/tuition")
def get_student_tuition(student_id: str):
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

        student_row = conn.execute(
            "SELECT student_id FROM student_accounts WHERE student_id = ?",
            (code,),
        ).fetchone()

        if student_row is None:
            return error_json(
                404,
                "STUDENT_NOT_FOUND",
                f"Không tìm thấy hồ sơ tài chính của sinh viên '{code}'.",
            )

        rows = conn.execute(
            """
            SELECT semester, name, amount, paid
            FROM tuition_items
            WHERE student_id = ?
            ORDER BY id ASC
            """,
            (code,),
        ).fetchall()
    except sqlite3.Error:
        return error_json(
            500,
            "INTERNAL_SERVER_ERROR",
            "Lỗi truy vấn cơ sở dữ liệu học phí.",
        )
    finally:
        if conn is not None:
            conn.close()

    items = []
    total = 0
    paid_total = 0

    for row in rows:
        amount = int(row["amount"])
        paid = int(row["paid"])
        if amount < 0 or paid < 0 or paid > amount:
            return error_json(
                500,
                "DATA_INTEGRITY_ERROR",
                "Dữ liệu học phí không nhất quán.",
            )
        total += amount
        paid_total += paid
        items.append(
            {
                "semester": row["semester"],
                "name": row["name"],
                "amount": amount,
                "paid": paid,
                "status": compute_item_status(amount, paid),
            }
        )

    debt = total - paid_total

    return {
        "student_id": code,
        "total": total,
        "paid": paid_total,
        "debt": debt,
        "items": items,
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8002)