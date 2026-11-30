"""
Database setup, schema migration, and seed data for Early Academic Warning System.
SQLite with users, students, academic_records, interventions, audit_logs, and notifications.
"""
import sqlite3
import os
import sys
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from utils.security import hash_password, verify_password

DB_PATH = os.path.join(os.path.dirname(__file__), 'eaws.db')

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def hash_pw(pw):
    """Backward-compatible wrapper using secure bcrypt."""
    return hash_password(pw)

def migrate_existing_db(conn):
    """Migrate existing tables to ensure new columns and tables are present."""
    c = conn.cursor()
    
    # Check users table columns
    user_cols = [r['name'] for r in c.execute("PRAGMA table_info(users)").fetchall()]
    if 'is_active' not in user_cols:
        c.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")
    if 'created_at' not in user_cols:
        c.execute("ALTER TABLE users ADD COLUMN created_at TIMESTAMP DEFAULT NULL")
    if 'updated_at' not in user_cols:
        c.execute("ALTER TABLE users ADD COLUMN updated_at TIMESTAMP DEFAULT NULL")
    if 'email' not in user_cols:
        c.execute("ALTER TABLE users ADD COLUMN email TEXT DEFAULT NULL")
    if 'mobile' not in user_cols:
        c.execute("ALTER TABLE users ADD COLUMN mobile TEXT DEFAULT NULL")

    # Seed demo Gmails and Indian Mobile numbers
    demo_contacts = {
        'admin':    ('admin.eaws@gmail.com',   '+919876543210'),
        'teacher1': ('dr.sharma@gmail.com',     '+919876543211'),
        'teacher2': ('prof.mehta@gmail.com',    '+919876543212'),
        'stu001':   ('aarav.singh@gmail.com',   '+919876543213'),
        'stu002':   ('priya.patel@gmail.com',   '+919876543214'),
        'stu003':   ('rahul.verma@gmail.com',   '+919876543215'),
        'stu004':   ('sneha.nair@gmail.com',    '+919876543216'),
        'stu005':   ('rohan.das@gmail.com',     '+919876543217'),
        'stu006':   ('meera.joshi@gmail.com',   '+919876543218'),
        'stu007':   ('karan.malhotra@gmail.com','+919876543219'),
        'stu008':   ('anjali.gupta@gmail.com',  '+919876543220'),
        'stu009':   ('vikram.reddy@gmail.com',  '+919876543221'),
        'stu010':   ('divya.shah@gmail.com',    '+919876543222'),
    }
    for uname, (gmail, ph) in demo_contacts.items():
        c.execute("UPDATE users SET email = ?, mobile = ? WHERE username = ? AND (email IS NULL OR mobile IS NULL)",
                  (gmail, ph, uname))

    # Fallback for any other created accounts
    other_users = c.execute("SELECT id, username FROM users WHERE email IS NULL OR mobile IS NULL").fetchall()
    for u in other_users:
        fallback_email = f"{u['username']}@gmail.com"
        fallback_mobile = f"+9198765{u['id']:05d}"
        c.execute("UPDATE users SET email = COALESCE(email, ?), mobile = COALESCE(mobile, ?) WHERE id = ?",
                  (fallback_email, fallback_mobile, u['id']))

    # Upgrade any legacy SHA-256 passwords to bcrypt
    users = c.execute("SELECT id, username, password FROM users").fetchall()
    legacy_default_passwords = {
        'admin': 'admin123',
        'teacher1': 'teach123',
        'teacher2': 'teach123',
        'stu001': 'stu123', 'stu002': 'stu123', 'stu003': 'stu123', 'stu004': 'stu123',
        'stu005': 'stu123', 'stu006': 'stu123', 'stu007': 'stu123', 'stu008': 'stu123',
        'stu009': 'stu123', 'stu010': 'stu123'
    }
    for u in users:
        stored = u['password']
        if not stored.startswith(('$2a$', '$2b$', '$2y$')):
            plain = legacy_default_passwords.get(u['username'], 'password123')
            new_hash = hash_password(plain)
            c.execute("UPDATE users SET password = ? WHERE id = ?", (new_hash, u['id']))

    conn.commit()

def init_db():
    conn = get_db()
    c = conn.cursor()

    # Core tables
    c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            username    TEXT UNIQUE NOT NULL,
            password    TEXT NOT NULL,
            role        TEXT NOT NULL CHECK(role IN ('student','teacher','admin')),
            email       TEXT DEFAULT NULL,
            mobile      TEXT DEFAULT NULL,
            is_active   INTEGER DEFAULT 1,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS students (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id       INTEGER UNIQUE REFERENCES users(id),
            roll_no       TEXT UNIQUE NOT NULL,
            department    TEXT NOT NULL,
            semester      INTEGER NOT NULL,
            teacher_id    INTEGER REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS academic_records (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id            INTEGER REFERENCES students(id),
            week                  INTEGER NOT NULL,
            attendance_pct        REAL,
            assignment_missed     INTEGER DEFAULT 0,
            assignment_delay_days REAL DEFAULT 0,
            internal_marks        REAL,
            quiz_score            REAL,
            lms_logins            INTEGER DEFAULT 0,
            activity_drop         REAL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS interventions (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id            INTEGER NOT NULL REFERENCES students(id),
            teacher_id            INTEGER NOT NULL REFERENCES users(id),
            type                  TEXT NOT NULL CHECK(type IN ('Counselling', 'Attendance Follow-up', 'Parent/Guardian Contact', 'Extra Assignment', 'Academic Support', 'Mentor Meeting')),
            reason                TEXT NOT NULL,
            notes                 TEXT,
            status                TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'In Progress', 'Completed')),
            risk_score_before     REAL,
            risk_score_after      REAL,
            created_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at            TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS audit_logs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER REFERENCES users(id),
            user_name   TEXT,
            action      TEXT NOT NULL,
            target_type TEXT,
            target_id   INTEGER,
            details     TEXT,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id),
            title       TEXT NOT NULL,
            message     TEXT NOT NULL,
            type        TEXT DEFAULT 'info',
            is_read     INTEGER DEFAULT 0,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    migrate_existing_db(conn)

    # Seed Users if not present
    existing_users = c.execute("SELECT COUNT(*) as c FROM users").fetchone()['c']
    if existing_users == 0:
        seed_users = [
            ('Admin User',     'admin',    hash_password('admin123'), 'admin'),
            ('Dr. Sharma',     'teacher1', hash_password('teach123'), 'teacher'),
            ('Prof. Mehta',    'teacher2', hash_password('teach123'), 'teacher'),
            ('Aarav Singh',    'stu001',   hash_password('stu123'),   'student'),
            ('Priya Patel',    'stu002',   hash_password('stu123'),   'student'),
            ('Rahul Verma',    'stu003',   hash_password('stu123'),   'student'),
            ('Sneha Nair',     'stu004',   hash_password('stu123'),   'student'),
            ('Rohan Das',      'stu005',   hash_password('stu123'),   'student'),
            ('Meera Joshi',    'stu006',   hash_password('stu123'),   'student'),
            ('Karan Malhotra', 'stu007',   hash_password('stu123'),   'student'),
            ('Anjali Gupta',   'stu008',   hash_password('stu123'),   'student'),
            ('Vikram Reddy',   'stu009',   hash_password('stu123'),   'student'),
            ('Divya Shah',     'stu010',   hash_password('stu123'),   'student'),
        ]
        for u in seed_users:
            c.execute("INSERT OR IGNORE INTO users (name,username,password,role) VALUES (?,?,?,?)", u)
        conn.commit()

    # Seed students if not present
    existing_students = c.execute("SELECT COUNT(*) as c FROM students").fetchone()['c']
    if existing_students == 0:
        student_data = [
            ('stu001', 'CS2021001', 'Computer Science', 5, 'teacher1'),
            ('stu002', 'CS2021002', 'Computer Science', 5, 'teacher1'),
            ('stu003', 'CS2021003', 'Computer Science', 5, 'teacher1'),
            ('stu004', 'CS2021004', 'Computer Science', 5, 'teacher1'),
            ('stu005', 'CS2021005', 'Computer Science', 5, 'teacher1'),
            ('stu006', 'IT2021001', 'Information Technology', 5, 'teacher2'),
            ('stu007', 'IT2021002', 'Information Technology', 5, 'teacher2'),
            ('stu008', 'IT2021003', 'Information Technology', 5, 'teacher2'),
            ('stu009', 'IT2021004', 'Information Technology', 5, 'teacher2'),
            ('stu010', 'IT2021005', 'Information Technology', 5, 'teacher2'),
        ]
        for su, roll, dept, sem, tu in student_data:
            uid = c.execute("SELECT id FROM users WHERE username=?", (su,)).fetchone()
            tid = c.execute("SELECT id FROM users WHERE username=?", (tu,)).fetchone()
            if uid and tid:
                c.execute("""INSERT OR IGNORE INTO students (user_id, roll_no, department, semester, teacher_id)
                             VALUES (?,?,?,?,?)""", (uid['id'], roll, dept, sem, tid['id']))
        conn.commit()

    # Seed academic records if not present
    existing_records = c.execute("SELECT COUNT(*) as c FROM academic_records").fetchone()['c']
    if existing_records == 0:
        random.seed(99)
        profiles = {
            'stu001': 0, 'stu002': 0, 'stu003': 1, 'stu004': 2, 'stu005': 1,
            'stu006': 0, 'stu007': 2, 'stu008': 1, 'stu009': 0, 'stu010': 2,
        }

        for su, profile in profiles.items():
            uid = c.execute("SELECT id FROM users WHERE username=?", (su,)).fetchone()
            if not uid: continue
            sid = c.execute("SELECT id FROM students WHERE user_id=?", (uid['id'],)).fetchone()
            if not sid: continue

            for week in range(1, 9):
                if profile == 0:
                    att   = random.uniform(80, 98) - week * 0.2
                    missed= random.randint(0, 1)
                    delay = random.uniform(0, 1.5)
                    marks = random.uniform(70, 95) - week * 0.3
                    quiz  = random.uniform(65, 92)
                    logins= random.randint(12, 22)
                    drop  = random.uniform(0.0, 0.15)
                elif profile == 1:
                    att   = random.uniform(60, 78) - week * 1.2
                    missed= random.randint(1, 4)
                    delay = random.uniform(1, 5)
                    marks = random.uniform(45, 65) - week * 1.0
                    quiz  = random.uniform(40, 65)
                    logins= random.randint(4, 12)
                    drop  = random.uniform(0.2, 0.5)
                else:  # high-risk
                    att   = random.uniform(30, 55) - week * 2
                    missed= random.randint(3, 8)
                    delay = random.uniform(4, 14)
                    marks = random.uniform(20, 45) - week * 1.5
                    quiz  = random.uniform(15, 40)
                    logins= random.randint(0, 5)
                    drop  = random.uniform(0.5, 0.95)

                att   = max(0, min(100, att))
                marks = max(0, min(100, marks))
                quiz  = max(0, min(100, quiz))

                c.execute("""INSERT INTO academic_records
                    (student_id,week,attendance_pct,assignment_missed,assignment_delay_days,
                     internal_marks,quiz_score,lms_logins,activity_drop)
                    VALUES (?,?,?,?,?,?,?,?,?)""",
                    (sid['id'], week, round(att,2), missed, round(delay,2),
                     round(marks,2), round(quiz,2), logins, round(drop,3)))
        conn.commit()

    # Seed sample interventions for demonstration if table is empty
    existing_interventions = c.execute("SELECT COUNT(*) as c FROM interventions").fetchone()['c']
    if existing_interventions == 0:
        # Teacher 1 (id=2), Teacher 2 (id=3)
        # stu004 (high risk) has a completed intervention showing improvement
        s4 = c.execute("SELECT s.id FROM students s JOIN users u ON s.user_id=u.id WHERE u.username='stu004'").fetchone()
        t1 = c.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()
        s3 = c.execute("SELECT s.id FROM students s JOIN users u ON s.user_id=u.id WHERE u.username='stu003'").fetchone()
        
        if s4 and t1:
            c.execute("""
                INSERT INTO interventions (student_id, teacher_id, type, reason, notes, status, risk_score_before, risk_score_after)
                VALUES (?, ?, 'Parent/Guardian Contact', 'Repeated missed assignments and attendance below 50%', 
                        'Spoke with parents; student was unwell in week 4. Remedial schedule arranged.', 'Completed', 88.5, 69.2)
            """, (s4['id'], t1['id']))
        
        if s3 and t1:
            c.execute("""
                INSERT INTO interventions (student_id, teacher_id, type, reason, notes, status, risk_score_before, risk_score_after)
                VALUES (?, ?, 'Counselling', 'Internal marks drop and inconsistent LMS activity', 
                        'Scheduled weekly check-in every Monday morning.', 'In Progress', 58.0, 52.4)
            """, (s3['id'], t1['id']))

        conn.commit()

    # Seed initial demo notifications if table is empty
    notif_count = c.execute("SELECT COUNT(*) as c FROM notifications").fetchone()['c']
    if notif_count == 0:
        t1 = c.execute("SELECT id FROM users WHERE username='teacher1'").fetchone()
        s4 = c.execute("SELECT id FROM users WHERE username='stu004'").fetchone()
        s1 = c.execute("SELECT id FROM users WHERE username='stu001'").fetchone()
        adm = c.execute("SELECT id FROM users WHERE username='admin'").fetchone()

        seed_notifs = []
        if t1:
            seed_notifs.append((t1['id'], '🚨 High Risk Alert', 'Student Sneha Nair (CS2021004) has entered High Risk band (Risk Score: 78.4). Immediate check-in recommended.', 'warning', 0))
            seed_notifs.append((t1['id'], '📉 Trajectory Warning', 'Student Rahul Verma (CS2021003) attendance dropped by 6.2% over recent weeks.', 'warning', 0))
            seed_notifs.append((t1['id'], '🎯 Intervention Logged', 'Parent/Guardian Contact successfully recorded for Sneha Nair.', 'info', 1))
        if s4:
            seed_notifs.append((s4['id'], '🧑‍🏫 Mentor Outreach', 'Dr. Sharma has scheduled an Academic Support & Counseling session for you.', 'info', 0))
            seed_notifs.append((s4['id'], '⚠️ Attendance Alert', 'Your current attendance (48.0%) is below the institutional 75% requirement. Try the What-If simulator to plan recovery.', 'warning', 0))
        if s1:
            seed_notifs.append((s1['id'], '🎉 Safe Academic Standing', 'Your academic metrics are strong (Risk: 18.2/100). Continue regular assignment submissions.', 'success', 0))
        if adm:
            seed_notifs.append((adm['id'], '🤖 Model Status', 'Random Forest Model is active with 96.8% Recall and 0.982 ROC-AUC.', 'info', 0))
            seed_notifs.append((adm['id'], '🛡️ Security Audit', 'All system endpoints are guarded by Bcrypt and Session-level identity isolation.', 'info', 1))

        for n in seed_notifs:
            c.execute("INSERT INTO notifications (user_id, title, message, type, is_read) VALUES (?, ?, ?, ?, ?)", n)
        conn.commit()

    conn.close()
    print(f"✅ Database initialized and migrated at {DB_PATH}")

if __name__ == '__main__':
    init_db()
