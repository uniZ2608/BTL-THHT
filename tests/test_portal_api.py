"""Portal contract tests with simulated upstream HTTP responses, not a Finance implementation."""
import httpx
import pytest
from fastapi.testclient import TestClient

from portal_service.app import app

STUDENT = {
    "student_id": "B24DCCC001", "full_name": "Sinh viên thử nghiệm", "class_name": "D24",
    "major": "CNTT", "faculty": "CNTT", "academic_year": "2024-2028",
    "email": "example@student.edu.vn", "status": "Đang học",
}
FINANCE = {
    "student_id": "B24DCCC001", "total": 1000000, "paid": 400000, "debt": 600000,
    "items": [{"semester": "HK1", "name": "Học phí", "amount": 1000000, "paid": 400000, "status": "Đóng một phần"}],
}


@pytest.fixture
def setup_client():
    def make(academic=STUDENT, finance=FINANCE, academic_code=200, finance_code=200, exception=None):
        calls = []
        def upstream(request):
            calls.append(str(request.url))
            if request.url.port == 8001:
                if exception == "academic_timeout":
                    raise httpx.ReadTimeout("timeout", request=request)
                return httpx.Response(academic_code, json=academic)
            if exception == "finance_offline":
                raise httpx.ConnectError("offline", request=request)
            if exception == "finance_timeout":
                raise httpx.ReadTimeout("timeout", request=request)
            if exception == "finance_invalid_json":
                return httpx.Response(200, text="not json")
            return httpx.Response(finance_code, json=finance)
        app.state.http_transport = httpx.MockTransport(upstream)
        return TestClient(app), calls
    yield make
    if hasattr(app.state, "http_transport"):
        del app.state.http_transport


def test_success_normalizes_and_calls_both(setup_client):
    client, calls = setup_client()
    response = client.get('/api/student-overview/b24dccc001')
    assert response.status_code == 200
    assert response.json() == {"student": STUDENT, "finance": FINANCE, "finance_status": "available", "finance_message": None}
    assert calls == ['http://127.0.0.1:8001/api/students/B24DCCC001', 'http://127.0.0.1:8002/api/students/B24DCCC001/tuition']


def test_bad_input_is_rejected_before_calling_upstream(setup_client):
    client, calls = setup_client()
    assert client.get('/api/student-overview/B24@001').status_code == 400
    assert not calls


def test_missing_student_does_not_call_finance(setup_client):
    client, calls = setup_client(academic_code=404)
    response = client.get('/api/student-overview/B24DCCC999')
    assert response.status_code == 404 and response.json()['error'] == 'STUDENT_NOT_FOUND'
    assert len(calls) == 1


@pytest.mark.parametrize('options,status', [({'exception': 'academic_timeout'}, 504), ({'academic_code': 500}, 502), ({'academic': {}}, 502)])
def test_academic_failure_is_controlled(setup_client, options, status):
    client, calls = setup_client(**options)
    assert client.get('/api/student-overview/B24DCCC001').status_code == status
    assert len(calls) == 1


@pytest.mark.parametrize('options', [
    {'exception': 'finance_offline'}, {'exception': 'finance_timeout'},
    {'exception': 'finance_invalid_json'}, {'finance_code': 500}, {'finance_code': 404},
    {'finance': {}}, {'finance': {**FINANCE, 'total': None}},
    {'finance': {**FINANCE, 'student_id': 'B24DCCC002'}},
])
def test_finance_failure_preserves_student_and_never_reports_zero(setup_client, options):
    client, _ = setup_client(**options)
    response = client.get('/api/student-overview/B24DCCC001')
    assert response.status_code == 200
    assert response.json()['student'] == STUDENT
    assert response.json()['finance'] is None
    assert response.json()['finance_status'] == 'unavailable'


def test_empty_tuition_is_different_from_error(setup_client):
    finance = {'student_id': 'B24DCCC001', 'total': 0, 'paid': 0, 'debt': 0, 'items': []}
    client, _ = setup_client(finance=finance)
    result = client.get('/api/student-overview/B24DCCC001').json()
    assert result['finance_status'] == 'available' and result['finance'] == finance


def test_configured_upstream_urls(setup_client, monkeypatch):
    client, _ = setup_client()
    seen = []
    def upstream(request):
        seen.append(str(request.url))
        return httpx.Response(200, json=STUDENT if request.url.host == 'academic.example' else FINANCE)
    app.state.http_transport = httpx.MockTransport(upstream)
    monkeypatch.setenv('ACADEMIC_BASE_URL', 'http://academic.example')
    monkeypatch.setenv('FINANCE_BASE_URL', 'http://finance.example')
    assert client.get('/api/student-overview/B24DCCC001').status_code == 200
    assert [httpx.URL(url).host for url in seen] == ['academic.example', 'finance.example']


def test_static_frontend_available(setup_client):
    client, _ = setup_client()
    assert client.get('/').status_code == 200
    assert client.get('/app.js').status_code == 200
    assert client.get('/style.css').status_code == 200
