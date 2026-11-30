"""
Admin Routes & Security Tests for EAWS.
Verifies institutional stats, ML metadata telemetry, user lifecycle CRUD, and audit logging.
"""
import unittest
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app
from database.db import get_db

class TestAdmin(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_student_and_teacher_forbidden_from_admin(self):
        # Student cannot call admin
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res1 = self.client.get('/api/admin/stats')
        self.assertEqual(res1.status_code, 403)

        # Teacher cannot call admin
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res2 = self.client.get('/api/admin/stats')
        self.assertEqual(res2.status_code, 403)

    def test_admin_stats(self):
        self.client.post('/api/login', json={'username': 'admin', 'password': 'admin123'})
        res = self.client.get('/api/admin/stats')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn('total_students', data)
        self.assertIn('total_teachers', data)
        self.assertIn('risk_distribution', data)

    def test_admin_model_info(self):
        self.client.post('/api/login', json={'username': 'admin', 'password': 'admin123'})
        res = self.client.get('/api/admin/model-info')
        self.assertEqual(res.status_code, 200)
        info = res.get_json()
        self.assertIn('metrics', info)
        self.assertIn('features', info)

    def test_user_lifecycle_crud(self):
        self.client.post('/api/login', json={'username': 'admin', 'password': 'admin123'})
        
        import uuid
        uname = f"stu_{uuid.uuid4().hex[:8]}"
        payload = {
            'name': 'Test New Student',
            'username': uname,
            'password': 'password123',
            'role': 'student',
            'department': 'Computer Science',
            'roll_no': f"CS{uuid.uuid4().hex[:6]}"
        }
        res_create = self.client.post('/api/admin/users', json=payload)
        self.assertEqual(res_create.status_code, 201)
        uid = res_create.get_json()['user_id']

        # 2. Deactivate user
        res_deact = self.client.put(f'/api/admin/users/{uid}', json={'is_active': 0})
        self.assertEqual(res_deact.status_code, 200)

        # 3. Reset password
        res_reset = self.client.put(f'/api/admin/users/{uid}', json={'password': 'newpassword123'})
        self.assertEqual(res_reset.status_code, 200)

        # 4. Soft-delete / Archive
        res_del = self.client.delete(f'/api/admin/users/{uid}')
        self.assertEqual(res_del.status_code, 200)

    def test_audit_logs(self):
        self.client.post('/api/login', json={'username': 'admin', 'password': 'admin123'})
        res = self.client.get('/api/admin/audit-logs')
        self.assertEqual(res.status_code, 200)
        logs = res.get_json()
        self.assertIsInstance(logs, list)

if __name__ == '__main__':
    unittest.main()
