from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent / "finance.db"

SAMPLE_ACCOUNTS = [
    ("B24DCCC001", "Đã đóng đủ học phí"),
    ("B24DCCC002", "Đóng một phần học phí"),
    ("B24DCCC003", "Chưa đóng học phí"),
    ("B24DCCC004", "Bảo lưu - Không phát sinh khoản học phí"),
    ("B24DCCC005", "Đã đóng đủ học phí"),
]

SAMPLE_TUITION_ITEMS = [
    # B24DCCC001: Đã đóng đủ (debt = 0)
    ("B24DCCC001", "HK1 2024-2025", "Học phí tín chỉ học kỳ 1", 8500000, 8500000),
    ("B24DCCC001", "HK2 2024-2025", "Học phí tín chỉ học kỳ 2", 9000000, 9000000),
    # B24DCCC002: Đóng một phần (debt = 5,000,000)
    ("B24DCCC002", "HK1 2024-2025", "Học phí tín chỉ học kỳ 1", 8500000, 8500000),
    ("B24DCCC002", "HK2 2024-2025", "Học phí tín chỉ học kỳ 2", 9000000, 4000000),
    # B24DCCC003: Chưa đóng (paid = 0, debt = 16,500,000)
    ("B24DCCC003", "HK1 2024-2025", "Học phí tín chỉ học kỳ 1", 8000000, 0),
    ("B24DCCC003", "HK2 2024-2025", "Học phí tín chỉ học kỳ 2", 8500000, 0),
    # B24DCCC004: Không có khoản học phí nào trong bảng tuition_items
    # B24DCCC005: Đã đóng đủ (debt = 0)
    ("B24DCCC005", "HK1 2024-2025", "Học phí tín chỉ học kỳ 1", 8200000, 8200000),
    ("B24DCCC005", "HK1 2024-2025", "Bảo hiểm y tế sinh viên", 680000, 680000),
]


def init_database():
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("PRAGMA foreign_keys = ON")
        cursor = conn.cursor()
        cursor.execute("DROP TABLE IF EXISTS tuition_items")
        cursor.execute("DROP TABLE IF EXISTS student_accounts")

        cursor.execute(
            """
            CREATE TABLE student_accounts (
                student_id TEXT PRIMARY KEY,
                note TEXT NOT NULL
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE tuition_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                semester TEXT NOT NULL,
                name TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK (amount >= 0),
                paid INTEGER NOT NULL CHECK (paid >= 0 AND paid <= amount),
                FOREIGN KEY (student_id) REFERENCES student_accounts(student_id)
            )
            """
        )

        cursor.executemany(
            "INSERT INTO student_accounts (student_id, note) VALUES (?, ?)",
            SAMPLE_ACCOUNTS,
        )
        cursor.executemany(
            """
            INSERT INTO tuition_items (student_id, semester, name, amount, paid)
            VALUES (?, ?, ?, ?, ?)
            """,
            SAMPLE_TUITION_ITEMS,
        )
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_database()
    print(f"Đã khởi tạo {DB_PATH.name} thành công.")