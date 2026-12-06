import unittest
from fastapi.testclient import TestClient

from finance_service.init_db import init_database
from finance_service.app import app


class TestFinanceAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_database()
        cls.client = TestClient(app)

    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"service": "finance", "status": "ok"})

    def test_paid_in_full_student(self):
        res = self.client.get("/api/students/b24dccc001/tuition")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["student_id"], "B24DCCC001")
        self.assertEqual(data["total"], 17500000)
        self.assertEqual(data["paid"], 17500000)
        self.assertEqual(data["debt"], 0)
        self.assertEqual(len(data["items"]), 2)

    def test_partially_paid_student(self):
        res = self.client.get("/api/students/B24DCCC002/tuition")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 17500000)
        self.assertEqual(data["paid"], 12500000)
        self.assertEqual(data["debt"], 5000000)

    def test_unpaid_student(self):
        res = self.client.get("/api/students/B24DCCC003/tuition")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 16500000)
        self.assertEqual(data["paid"], 0)
        self.assertEqual(data["debt"], 16500000)

    def test_empty_tuition_student(self):
        res = self.client.get("/api/students/B24DCCC004/tuition")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total"], 0)
        self.assertEqual(data["paid"], 0)
        self.assertEqual(data["debt"], 0)
        self.assertEqual(data["items"], [])

    def test_invalid_student_id(self):
        res = self.client.get("/api/students/B24@001/tuition")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json()["error"], "INVALID_STUDENT_ID")

    def test_not_found_student(self):
        res = self.client.get("/api/students/B24DCCC999/tuition")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json()["error"], "STUDENT_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()