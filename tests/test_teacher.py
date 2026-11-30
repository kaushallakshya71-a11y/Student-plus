"""
Teacher Routes & Intervention Tests for EAWS.
Verifies cohort roster retrieval, filtering, student deep-dives, intervention lifecycle, and outcome tracking.
"""
import unittest
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app
from database.db import get_db

class TestTeacher(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        db = get_db()
        self.t1_id = db.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()['id']
        self.s1 = db.execute("SELECT s.id as sid, u.id as uid FROM students s JOIN users u ON s.user_id=u.id WHERE u.username='stu001'").fetchone()
        db.close()

    def test_student_cannot_access_teacher_api(self):
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res = self.client.get(f'/api/teacher/{self.t1_id}/students')
        self.assertEqual(res.status_code, 403)

    def test_teacher_roster_and_filtering(self):
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res = self.client.get(f'/api/teacher/{self.t1_id}/students')
        self.assertEqual(res.status_code, 200)
        students = res.get_json()
        self.assertGreater(len(students), 0)

        # Test filtering by risk level
        res_filter = self.client.get(f'/api/teacher/{self.t1_id}/students?risk_level=High')
        self.assertEqual(res_filter.status_code, 200)
        high_students = res_filter.get_json()
        for s in high_students:
            self.assertEqual(s['risk_category'], 'High')

    def test_teacher_student_full_detail(self):
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res = self.client.get(f'/api/teacher/student/{self.s1["uid"]}/full')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn('profile', data)
        self.assertIn('risk', data)
        self.assertIn('timeline', data)
        self.assertIn('interventions', data)

    def test_create_and_update_intervention(self):
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        
        # 1. Create intervention
        payload = {
            'student_id': self.s1['sid'],
            'type': 'Mentor Meeting',
            'reason': 'Academic guidance and assignment review',
            'notes': 'Discussed study plan for week 6.',
            'status': 'In Progress'
        }
        res_create = self.client.post('/api/teacher/interventions', json=payload)
        self.assertEqual(res_create.status_code, 201)
        int_id = res_create.get_json()['intervention_id']

        # 2. Update intervention to Completed
        res_update = self.client.put(f'/api/teacher/interventions/{int_id}', json={
            'status': 'Completed',
            'notes': 'Student demonstrated consistent attendance improvement.'
        })
        self.assertEqual(res_update.status_code, 200)

    def test_export_cohort_csv(self):
        """Verify teacher can export student cohort to CSV."""
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res = self.client.get(f'/api/teacher/{self.t1_id}/export-csv')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.mimetype, 'text/csv')
        csv_text = res.data.decode('utf-8')
        self.assertIn('Student Name', csv_text)
        self.assertIn('Roll Number', csv_text)
        self.assertIn('Risk Score (0-100)', csv_text)

    def test_parent_alert_dispatch(self):
        """Verify automated WhatsApp parent alert dispatch, intervention logging, and notifications."""
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        payload = {
            'channel': 'whatsapp',
            'custom_note': 'Please ensure timely homework completion.'
        }
        res = self.client.post(f'/api/teacher/student/{self.s1["uid"]}/parent-alert', json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data['success'])
        self.assertEqual(data['channel'], 'whatsapp')
        self.assertIn('intervention_id', data)

        # Verify intervention logged in DB
        db = get_db()
        row = db.execute("SELECT * FROM interventions WHERE id=?", (data['intervention_id'],)).fetchone()
        db.close()
        self.assertIsNotNone(row)
        self.assertEqual(row['type'], 'Parent/Guardian Contact')
        self.assertEqual(row['status'], 'Completed')

    def test_bulk_csv_upload(self):
        """Verify bulk uploading weekly academic telemetry records via CSV."""
        import io
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        csv_content = (
            "roll_no,week,attendance_pct,assignment_missed,assignment_delay_days,internal_marks,quiz_score,lms_logins,activity_drop\n"
            "CS2021001,9,88.5,0,0.5,72.0,75.0,14,0.02\n"
            "CS2021002,9,64.0,2,3.5,45.0,50.0,6,0.25\n"
        )
        data = {
            'file': (io.BytesIO(csv_content.encode('utf-8')), 'weekly_records.csv')
        }
        res = self.client.post(f'/api/teacher/{self.t1_id}/upload-csv', data=data, content_type='multipart/form-data')
        self.assertEqual(res.status_code, 200)
        json_data = res.get_json()
        self.assertTrue(json_data['success'])
        self.assertEqual(json_data['records_processed'], 2)

if __name__ == '__main__':
    unittest.main()
