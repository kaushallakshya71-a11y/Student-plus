"""
Synthetic Student Dataset Generator for EAWS (Early Academic Warning System)
=============================================================================
DISCLAIMER:
This dataset is synthetically generated for prototyping, academic research,
and system demonstration. It simulates realistic student academic and behavioral
patterns including contradictory signals, diverse behavioral archetypes,
and natural variance. It does NOT represent actual identifiable individuals.
=============================================================================
"""
import os
import numpy as np
import pandas as pd

np.random.seed(42)
N_STUDENTS = 650

def generate_synthetic_dataset(n: int = N_STUDENTS) -> pd.DataFrame:
    """
    Generates a realistic student academic performance dataset containing:
    - 7 behavioral student archetypes
    - Non-deterministic probabilistic target risk labels
    - Contradictory signals (e.g. offline learners, proxy attendance)
    - Realistic noise and missing values
    """
    data = []

    # Archetype distribution:
    # 0: Consistent High Achiever (~30%)
    # 1: Struggling but Diligent (~18%)
    # 2: Chronic Absentee (~16%)
    # 3: Disengaged Procrastinator (~14%)
    # 4: Sudden Distress / Burnout (~10%)
    # 5: Offline Learner Outlier (~6%)
    # 6: Proxy Attendance Contradiction (~6%)
    archetypes = np.random.choice(
        [0, 1, 2, 3, 4, 5, 6],
        size=n,
        p=[0.30, 0.18, 0.16, 0.14, 0.10, 0.06, 0.06]
    )

    for i, arch in enumerate(archetypes):
        if arch == 0:
            # Consistent High Achiever (Safe)
            att       = np.random.uniform(85, 99)
            trend     = np.random.uniform(-2, 4)
            missed    = np.random.choice([0, 1], p=[0.85, 0.15])
            delay     = np.random.uniform(0, 1.5)
            marks     = np.random.uniform(75, 96)
            quiz      = np.random.uniform(72, 98)
            logins    = np.random.randint(14, 28)
            drop      = np.random.uniform(0.0, 0.15)
            latent_risk = -2.5

        elif arch == 1:
            # Struggling but Diligent (Attends, but conceptual difficulties)
            att       = np.random.uniform(78, 92)
            trend     = np.random.uniform(-3, 2)
            missed    = np.random.choice([0, 1, 2], p=[0.6, 0.3, 0.1])
            delay     = np.random.uniform(0.5, 3.0)
            marks     = np.random.uniform(42, 60)
            quiz      = np.random.uniform(40, 58)
            logins    = np.random.randint(10, 20)
            drop      = np.random.uniform(0.05, 0.25)
            latent_risk = 0.2

        elif arch == 2:
            # Chronic Absentee (High Risk due to attendance)
            att       = np.random.uniform(32, 62)
            trend     = np.random.uniform(-18, -4)
            missed    = np.random.randint(3, 8)
            delay     = np.random.uniform(4.0, 14.0)
            marks     = np.random.uniform(25, 52)
            quiz      = np.random.uniform(20, 50)
            logins    = np.random.randint(1, 8)
            drop      = np.random.uniform(0.35, 0.85)
            latent_risk = 2.4

        elif arch == 3:
            # Disengaged Procrastinator (Late submissions, misses deadlines)
            att       = np.random.uniform(55, 75)
            trend     = np.random.uniform(-8, 0)
            missed    = np.random.randint(2, 7)
            delay     = np.random.uniform(5.0, 16.0)
            marks     = np.random.uniform(35, 62)
            quiz      = np.random.uniform(32, 64)
            logins    = np.random.randint(3, 11)
            drop      = np.random.uniform(0.25, 0.65)
            latent_risk = 1.6

        elif arch == 4:
            # Sudden Distress / Burnout (Sharp drop from good performance)
            att       = np.random.uniform(50, 72)
            trend     = np.random.uniform(-20, -10)
            missed    = np.random.randint(2, 6)
            delay     = np.random.uniform(3.0, 10.0)
            marks     = np.random.uniform(30, 55)
            quiz      = np.random.uniform(35, 60)
            logins    = np.random.randint(2, 9)
            drop      = np.random.uniform(0.55, 0.95)
            latent_risk = 1.9

        elif arch == 5:
            # Offline Learner Outlier (Contradictory: Low LMS, but great marks!)
            att       = np.random.uniform(76, 92)
            trend     = np.random.uniform(-2, 2)
            missed    = np.random.choice([0, 1], p=[0.8, 0.2])
            delay     = np.random.uniform(0, 2.0)
            marks     = np.random.uniform(78, 95)
            quiz      = np.random.uniform(74, 92)
            logins    = np.random.randint(1, 4)  # Very low LMS logins
            drop      = np.random.uniform(0.0, 0.2)
            latent_risk = -1.8  # Still safe!

        else:
            # Proxy Attendance Contradiction (High attendance, but failing!)
            att       = np.random.uniform(82, 96)  # Appears in class
            trend     = np.random.uniform(-2, 2)
            missed    = np.random.randint(4, 9)    # But doesn't submit work
            delay     = np.random.uniform(6.0, 15.0)
            marks     = np.random.uniform(20, 42)  # Low exam marks
            quiz      = np.random.uniform(22, 45)
            logins    = np.random.randint(1, 6)
            drop      = np.random.uniform(0.3, 0.7)
            latent_risk = 1.7  # High risk despite attendance!

        # Add Gaussian noise across indicators
        att    = np.clip(att + np.random.normal(0, 3.0), 0, 100)
        trend  = np.clip(trend + np.random.normal(0, 1.5), -30, 20)
        marks  = np.clip(marks + np.random.normal(0, 3.5), 0, 100)
        quiz   = np.clip(quiz + np.random.normal(0, 3.5), 0, 100)
        delay  = max(0.0, delay + np.random.normal(0, 1.0))
        drop   = np.clip(drop + np.random.normal(0, 0.05), 0.0, 1.0)
        logins = max(0, int(logins + np.random.normal(0, 1.5)))

        # Probabilistic logistic risk determination with noise
        # This avoids deterministic "if att < 65: label = 1"
        noise = np.random.normal(0, 0.6)
        prob = 1.0 / (1.0 + np.exp(-(latent_risk + noise)))
        label = 1 if prob >= 0.50 else 0

        # Inject realistic missing values in 2% of records for robust preprocessor testing
        if np.random.rand() < 0.025:
            quiz = np.nan
        if np.random.rand() < 0.020:
            delay = np.nan

        data.append({
            'student_id':            i + 1,
            'attendance_pct':        round(att, 2),
            'attendance_trend':      round(trend, 2),
            'assignment_missed':     missed,
            'assignment_delay_days': round(delay, 2) if not np.isnan(delay) else np.nan,
            'internal_marks':        round(marks, 2),
            'quiz_score':            round(quiz, 2) if not np.isnan(quiz) else np.nan,
            'lms_logins':            logins,
            'activity_drop':         round(drop, 3),
            'label':                 label
        })

    return pd.DataFrame(data)

if __name__ == '__main__':
    df = generate_synthetic_dataset(N_STUDENTS)
    out_path = os.path.join(os.path.dirname(__file__), 'students_data.csv')
    df.to_csv(out_path, index=False)

    print(f"✅ Generated realistic synthetic dataset with {len(df)} records at: {out_path}")
    print(f"   At-Risk students (Class 1) : {df['label'].sum()} ({df['label'].mean()*100:.1f}%)")
    print(f"   On-Track students (Class 0): {(df['label'] == 0).sum()} ({(1-df['label'].mean())*100:.1f}%)")
    print(f"   Missing values detected    : {df.isna().sum().sum()} fields across columns")
