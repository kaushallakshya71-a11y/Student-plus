"""
Machine Learning Pipeline & Inference Unit Tests for EAWS.
Verifies data generation, missing value tolerance, prediction sanity, and explainability.
"""
import unittest
import sys, os
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from ml.generate_data import generate_synthetic_dataset
from utils.risk_service import compute_risk, generate_personalized_recommendations

class TestML(unittest.TestCase):
    def test_synthetic_data_generator(self):
        df = generate_synthetic_dataset(100)
        self.assertEqual(len(df), 100)
        expected_cols = [
            'student_id', 'attendance_pct', 'attendance_trend', 'assignment_missed',
            'assignment_delay_days', 'internal_marks', 'quiz_score', 'lms_logins',
            'activity_drop', 'label'
        ]
        for col in expected_cols:
            self.assertIn(col, df.columns)

    def test_safe_student_prediction(self):
        safe_record = {
            'attendance_pct': 95.0,
            'attendance_trend': 2.0,
            'assignment_missed': 0,
            'assignment_delay_days': 0.5,
            'internal_marks': 90.0,
            'quiz_score': 88.0,
            'lms_logins': 22,
            'activity_drop': 0.05
        }
        score, cat, reasons, sugg = compute_risk(safe_record)
        self.assertLessEqual(score, 40.0)
        self.assertEqual(cat, 'Low')
        self.assertGreater(len(sugg), 0)

    def test_high_risk_student_prediction(self):
        high_risk_record = {
            'attendance_pct': 42.0,
            'attendance_trend': -12.0,
            'assignment_missed': 5,
            'assignment_delay_days': 9.0,
            'internal_marks': 32.0,
            'quiz_score': 30.0,
            'lms_logins': 2,
            'activity_drop': 0.75
        }
        score, cat, reasons, sugg = compute_risk(high_risk_record)
        self.assertGreaterEqual(score, 65.0)
        self.assertEqual(cat, 'High')
        self.assertIn("below the institutional 75% threshold", reasons[0])
        # Verify personalized recommendations address attendance
        att_sugg = any("attendance" in s.lower() for s in sugg)
        self.assertTrue(att_sugg)

    def test_tolerance_to_missing_values(self):
        incomplete_record = {
            'attendance_pct': 60.0,
            'internal_marks': 50.0
            # missing quiz_score, lms_logins, etc.
        }
        score, cat, reasons, sugg = compute_risk(incomplete_record)
        self.assertIsInstance(score, float)
        self.assertIn(cat, ['Low', 'Medium', 'High'])
        self.assertGreater(len(reasons), 0)

if __name__ == '__main__':
    unittest.main()
