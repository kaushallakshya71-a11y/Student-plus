"""
Authentication & Authorization Security Tests for EAWS.
Verifies bcrypt verification, session persistence, role protection, logout,
Gmail & Indian mobile login validation, password policy, and route protections.
"""
import unittest
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app
from database.db import get_db

class TestAuth(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def test_valid_login_admin(self):
        res = self.client.post('/api/login', json={'username': 'admin', 'password': 'admin123'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['role'], 'admin')
        self.assertEqual(data['name'], 'Admin User')

    def test_valid_login_student(self):
        res = self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['role'], 'student')

    def test_gmail_login(self):
        res = self.client.post('/api/login', json={'identifier': 'admin.eaws@gmail.com', 'password': 'admin123'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['role'], 'admin')
        self.assertEqual(data['email'], 'admin.eaws@gmail.com')

    def test_non_gmail_rejected(self):
        res = self.client.post('/api/login', json={'identifier': 'admin@outlook.com', 'password': 'admin123'})
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertIn('Only valid @gmail.com', data['error'])

    def test_indian_mobile_login(self):
        # Normalized or formatted with spaces
        res = self.client.post('/api/login', json={'identifier': '+91 9876543210', 'password': 'admin123'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['role'], 'admin')

    def test_invalid_mobile_rejected(self):
        res = self.client.post('/api/login', json={'identifier': '+91 1234567890', 'password': 'admin123'})
        self.assertEqual(res.status_code, 400)
        data = res.get_json()
        self.assertIn('Invalid Indian mobile number', data['error'])

    def test_invalid_password(self):
        res = self.client.post('/api/login', json={'username': 'admin', 'password': 'wrongpassword'})
        self.assertEqual(res.status_code, 401)
        data = res.get_json()
        self.assertIn('error', data)

    def test_invalid_username(self):
        res = self.client.post('/api/login', json={'username': 'nonexistent_user', 'password': 'password123'})
        self.assertEqual(res.status_code, 401)

    def test_empty_credentials(self):
        res = self.client.post('/api/login', json={'username': '', 'password': ''})
        self.assertEqual(res.status_code, 400)

    def test_me_unauthenticated(self):
        res = self.client.get('/api/me')
        self.assertEqual(res.status_code, 401)

    def test_logout(self):
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res = self.client.post('/api/logout')
        self.assertEqual(res.status_code, 200)
        res_me = self.client.get('/api/me')
        self.assertEqual(res_me.status_code, 401)

    def test_page_route_protection(self):
        # Unauthenticated user accessing /admin should redirect to /
        res = self.client.get('/admin')
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.headers.get('Location'), '/')
        self.assertIn('no-store', res.headers.get('Cache-Control', ''))

    def test_forgot_password_honest_response(self):
        res = self.client.post('/api/forgot-password', json={'identifier': 'admin.eaws@gmail.com'})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['status'], 'info')
        self.assertIn('not configured in this demo', data['message'])

    def test_profile_retrieval(self):
        self.client.post('/api/login', json={'username': 'admin', 'password': 'admin123'})
        res = self.client.get('/api/profile')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data['username'], 'admin')
        self.assertEqual(data['role'], 'admin')

if __name__ == '__main__':
    unittest.main()
