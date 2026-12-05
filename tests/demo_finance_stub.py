"""SIMULATED Finance for Portal demonstration only. Replace with member C's service."""
from fastapi import FastAPI

app = FastAPI(title="Finance simulator for Portal development")


@app.get('/api/students/{student_id}/tuition')
def tuition(student_id: str):
    if student_id == 'B24DCCC004':
        return {'student_id': student_id, 'total': 0, 'paid': 0, 'debt': 0, 'items': []}
    total = 5000000
    paid = {'B24DCCC001': total, 'B24DCCC002': 2000000,
            'B24DCCC003': 0, 'B24DCCC005': total}.get(student_id, 0)
    status = 'Đã đóng đủ' if paid == total else ('Chưa đóng' if paid == 0 else 'Đóng một phần')
    return {'student_id': student_id, 'total': total, 'paid': paid, 'debt': total - paid,
            'items': [{'semester': 'HK1 2024-2025', 'name': 'Học phí', 'amount': total,
                       'paid': paid, 'status': status}]}
