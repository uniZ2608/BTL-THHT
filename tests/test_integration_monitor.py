"""Kiểm tra nhật ký dùng CSDL tạm và mô phỏng các dịch vụ nguồn."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient
from portal_service.app import app

STUDENT = {"student_id": "B24DCCC001", "full_name": "Sinh viên", "class_name": "D24",
           "major": "CNTT", "faculty": "CNTT", "academic_year": "2024-2028",
           "email": "test@example.test", "status": "Đang học"}
FINANCE = {"student_id": "B24DCCC001", "total": 100, "paid": 20, "debt": 80, "items": []}


class MonitorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"INTEGRATION_LOG_DB": str(Path(self.tmp.name) / "trace.db")})
        self.env.start()
        self.offline = False
        self.request_ids = []
        def upstream(request):
            self.request_ids.append(request.headers.get('x-request-id'))
            if request.url.port == 8001:
                return httpx.Response(200, json=STUDENT)
            if self.offline:
                raise httpx.ConnectError("offline", request=request)
            return httpx.Response(200, json=FINANCE)
        app.state.http_transport = httpx.MockTransport(upstream)
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()
        del app.state.http_transport
        self.env.stop()
        self.tmp.cleanup()

    def test_success_and_unavailable_are_recorded(self):
        ok = self.client.get('/api/student-overview/B24DCCC001')
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()['finance_status'], 'available')
        self.assertEqual(self.request_ids, [ok.headers['x-request-id']] * 2)
        self.offline = True
        failure = self.client.get('/api/student-overview/B24DCCC001')
        self.assertEqual(failure.json()['finance_status'], 'unavailable')
        self.assertIsNone(failure.json()['finance'])
        traces = self.client.get('/api/integration/traces').json()['traces']
        self.assertEqual(len(traces), 2)
        self.assertEqual(traces[0]['id'], failure.headers['x-request-id'])
        self.assertEqual(traces[0]['steps'][1]['failure'], 'unavailable')
        self.assertEqual(traces[1]['steps'][1]['status'], 200)

    def test_invalid_input_and_health(self):
        result = self.client.get('/api/student-overview/B24@001')
        self.assertEqual(result.status_code, 400)
        self.assertEqual(self.client.get('/api/integration/traces').json()['traces'][0]['steps'], [])
        self.offline = True
        health = self.client.get('/api/integration/health').json()['services']
        self.assertTrue(health['academic']['available'])
        self.assertFalse(health['finance']['available'])


if __name__ == '__main__':
    unittest.main()
