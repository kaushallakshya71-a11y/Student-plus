"""
Student Routes & Privacy Tests for EAWS.
Verifies data isolation, risk score computation, historical trajectory, and simulation.
"""
import unittest
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app
from database.db import get_db

class TestStudent(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        # Find ID for stu001 and stu002
        db = get_db()
        self.stu1 = db.execute("SELECT id FROM users WHERE username='stu001'").fetchone()['id']
        self.stu2 = db.execute("SELECT id FROM users WHERE username='stu002'").fetchone()['id']
        db.close()

    def test_unauthenticated_student_access(self):
        res = self.client.get(f'/api/student/{self.stu1}/risk')
        self.assertEqual(res.status_code, 401)

    def test_student_data_privacy_isolation(self):
        """Verify student 1 CANNOT read student 2's profile or risk score."""
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res = self.client.get(f'/api/student/{self.stu2}/risk')
        self.assertEqual(res.status_code, 403)
        res_prof = self.client.get(f'/api/student/{self.stu2}/profile')
        self.assertEqual(res_prof.status_code, 403)

    def test_student_self_access(self):
        """Verify student can read their own profile, risk, and trend."""
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res = self.client.get(f'/api/student/{self.stu1}/risk')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn('risk_score', data)
        self.assertIn('risk_category', data)
        self.assertIn('reasons', data)
        self.assertIn('recommendations', data)
        self.assertIn('trend_status', data)

    def test_what_if_simulation(self):
        """Test What-If simulator adjusts risk score properly."""
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        payload = {
            'attendance_pct': 95.0,
            'internal_marks': 85.0,
            'quiz_score': 85.0,
            'assignment_missed': 0,
            'lms_logins': 20
        }
        res = self.client.post(f'/api/student/{self.stu1}/simulate', json=payload)
        self.assertEqual(res.status_code, 200)
        sim = res.get_json()
        self.assertIn('baseline_score', sim)
        self.assertIn('scenario_score', sim)
        self.assertIn('improvement_points', sim)
        self.assertIn('disclaimer', sim)

    def test_what_if_simulation_invalid_input(self):
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res = self.client.post(f'/api/student/{self.stu1}/simulate', json={'attendance_pct': 150})
        self.assertEqual(res.status_code, 400)

if __name__ == '__main__':
    unittest.main()
