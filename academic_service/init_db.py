from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "academic.db"

SAMPLE_STUDENTS = [
    (
        "B24DCCC001",
        "Nguyễn Minh Anh",
        "D24CQCC01-B",
        "Công nghệ thông tin",
        "Khoa Công nghệ thông tin",
        "2024-2028",
        "anhnm.b24dccc001@student.edu.vn",
        "Đang học",
    ),
    (
        "B24DCCC002",
        "Trần Quốc Bảo",
        "D24CQCC01-B",
        "Công nghệ thông tin",
        "Khoa Công nghệ thông tin",
        "2024-2028",
        "baotq.b24dccc002@student.edu.vn",
        "Đang học",
    ),
    (
        "B24DCCC003",
        "Lê Thu Hà",
        "D24CQCC02-B",
        "Kỹ thuật phần mềm",
        "Khoa Công nghệ thông tin",
        "2024-2028",
        "halt.b24dccc003@student.edu.vn",
        "Đang học",
    ),
    (
        "B24DCCC004",
        "Phạm Đức Huy",
        "D24CQCC02-B",
        "An toàn thông tin",
        "Khoa An toàn thông tin",
        "2024-2028",
        "huypd.b24dccc004@student.edu.vn",
        "Bảo lưu",
    ),
    (
        "B24DCCC005",
        "Vũ Khánh Linh",
        "D24CQCC01-B",
        "Hệ thống thông tin",
        "Khoa Công nghệ thông tin",
        "2024-2028",
        "linhvk.b24dccc005@student.edu.vn",
        "Đang học",
    ),
]


def init_database():
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS students")
        cursor.execute(
            """
            CREATE TABLE students (
                student_id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                class_name TEXT NOT NULL,
                major TEXT NOT NULL,
                faculty TEXT NOT NULL,
                academic_year TEXT NOT NULL,
                email TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        cursor.executemany(
            """
            INSERT INTO students (
                student_id, full_name, class_name, major,
                faculty, academic_year, email, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            SAMPLE_STUDENTS,
        )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
    print(f"Đã khởi tạo {DB_PATH.name} với {len(SAMPLE_STUDENTS)} sinh viên mẫu.")
