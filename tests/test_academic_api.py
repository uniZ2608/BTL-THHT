from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient

from academic_service.app import app
from academic_service.init_db import init_database

STUDENT_KEYS = {
    "student_id",
    "full_name",
    "class_name",
    "major",
    "faculty",
    "academic_year",
    "email",
    "status",
}


def run_tests():
    init_database()

    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200 and r.json() == {"service": "academic", "status": "ok"}
        print("PASS - TC01: GET /health -> 200")

        r = client.get("/api/students/B24DCCC001")
        assert r.status_code == 200
        assert set(r.json().keys()) == STUDENT_KEYS and r.json()["student_id"] == "B24DCCC001"
        print("PASS - TC02: GET /api/students/B24DCCC001 -> 200")

        r = client.get("/api/students/b24dccc002")
        assert r.status_code == 200 and r.json()["student_id"] == "B24DCCC002"
        print("PASS - TC03: GET /api/students/b24dccc002 -> 200 (B24DCCC002)")

        r = client.get("/api/students/B24DCCC999")
        assert r.status_code == 404 and r.json()["error"] == "STUDENT_NOT_FOUND"
        print("PASS - TC04: GET /api/students/B24DCCC999 -> 404")

        r = client.get("/api/students/B24@001")
        assert r.status_code == 400 and r.json()["error"] == "INVALID_STUDENT_ID"
        print("PASS - TC05: GET /api/students/B24@001 -> 400")

        r = client.get("/api/students/B24")
        assert r.status_code == 400 and r.json()["error"] == "INVALID_STUDENT_ID"
        print("PASS - TC06: GET /api/students/B24 -> 400")

        r = client.get("/api/students/B24DCCC001", headers={"Origin": "http://127.0.0.1:8000"})
        assert r.headers.get("access-control-allow-origin") == "*"

        r = client.get("/api/students/' OR '1'='1")
        assert r.status_code == 400 and r.json()["error"] == "INVALID_STUDENT_ID"

    print("6/6 PASS")


if __name__ == "__main__":
    run_tests()
