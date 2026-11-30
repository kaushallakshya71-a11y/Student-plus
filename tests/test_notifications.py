"""
Unit & Integration Tests for StudentPlus Notification & Alert Engine.
Verifies fetching, unread counters, mark-as-read, and IDOR access isolation.
"""
import unittest
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app import app
from database.db import get_db

class TestNotifications(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        db = get_db()
        self.t1 = db.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()
        self.s1 = db.execute("SELECT id FROM users WHERE username='stu001'").fetchone()
        self.s4 = db.execute("SELECT id FROM users WHERE username='stu004'").fetchone()
        db.close()

    def test_unauthenticated_notifications_access(self):
        """Verify anonymous user cannot query notifications endpoint."""
        res = self.client.get('/api/notifications')
        self.assertEqual(res.status_code, 401)

    def test_get_notifications_authenticated(self):
        """Verify logged-in user can retrieve their notifications and unread counter."""
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res = self.client.get('/api/notifications')
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertIn('notifications', data)
        self.assertIn('unread_count', data)
        self.assertIsInstance(data['notifications'], list)

    def test_mark_notification_read(self):
        """Verify user can mark their own notification as read."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute("INSERT INTO notifications (user_id, title, message, type, is_read) VALUES (?, 'Test', 'Test msg', 'info', 0)", (self.t1['id'],))
        nid = cursor.lastrowid
        db.commit()
        db.close()

        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res = self.client.post(f'/api/notifications/{nid}/read')
        self.assertEqual(res.status_code, 200)

        # Verify in DB
        db = get_db()
        row = db.execute("SELECT is_read FROM notifications WHERE id=?", (nid,)).fetchone()
        db.close()
        self.assertEqual(row['is_read'], 1)

    def test_notification_idor_protection(self):
        """Verify user A CANNOT mark user B's notification as read (IDOR guard)."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute("INSERT INTO notifications (user_id, title, message, type, is_read) VALUES (?, 'Private Alert', 'Confidential', 'warning', 0)", (self.s4['id'],))
        nid = cursor.lastrowid
        db.commit()
        db.close()

        # Login as stu001 and try to mark stu004's notification as read
        self.client.post('/api/login', json={'username': 'stu001', 'password': 'stu123'})
        res = self.client.post(f'/api/notifications/{nid}/read')
        self.assertEqual(res.status_code, 403)

    def test_mark_all_read(self):
        """Verify marking all user's notifications as read."""
        self.client.post('/api/login', json={'username': 'teacher1', 'password': 'teach123'})
        res = self.client.post('/api/notifications/read-all')
        self.assertEqual(res.status_code, 200)

        res_check = self.client.get('/api/notifications')
        self.assertEqual(res_check.get_json()['unread_count'], 0)

if __name__ == '__main__':
    unittest.main()
