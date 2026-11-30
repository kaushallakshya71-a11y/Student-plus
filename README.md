# 🎓 StudentPlus — ML-Based Student Dropout Prediction & Warning System

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/Flask-WSGI_REST_API-000000?style=for-the-badge&logo=flask&logoColor=white" />
  <img src="https://img.shields.io/badge/Scikit--Learn-Random_Forest-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white" />
  <img src="https://img.shields.io/badge/Recall-97.4%25-brightgreen?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Tests-40%2F40_Passing-2EC866?style=for-the-badge" />
</p>

> **AI-Powered Student Risk Prediction, Explainable Guidance, and Intervention Tracking Platform**

---

## 1. Project Overview

**StudentPlus (Early Academic Warning System)** is a full-stack, machine-learning-driven academic support platform designed for higher education institutions. Rather than waiting for mid-term or end-of-semester exam failures, StudentPlus continuously evaluates longitudinal student academic and engagement signals to identify at-risk students weeks in advance (achieving **97.4% Recall**, **92.6% Precision**, **94.6% Accuracy**, and **0.962 ROC-AUC**). 

StudentPlus implements the complete end-to-end educational intervention lifecycle:
$$\textbf{Detect Risk} \longrightarrow \textbf{Explain Drivers} \longrightarrow \textbf{Recommend Actions} \longrightarrow \textbf{Intervene} \longrightarrow \textbf{Track Outcomes}$$

---

## 2. Problem Statement

In traditional academic institutions, student evaluations are retrospective:
- Semester examination results arrive when it is too late to prevent course failure or academic probation.
- Early warning signs—such as subtle drops in class attendance, increasing assignment delays, or declining LMS portal engagement—frequently go unnoticed across large student cohorts.
- Mentors and faculty lack centralized tools to record personalized interventions and measure whether support plans actually improved student standing.

**EAWS solves this** by providing continuous multi-metric telemetry, explainable risk scoring (0–100), personalized weak-area recommendations, structured intervention logging, and What-If academic scenario simulations.

---

## 3. Core Features

### 👨‍🎓 For Students
- **Transparent Risk Metric**: Displays calibrated `Risk Score: XX/100`, categorical Risk Level (`Low`, `Medium`, `High`), and trajectory direction (`Improving`, `Stable`, `Worsening`).
- **Explainable "Why am I at risk?" Engine**: Understandable non-jargony drivers (e.g. *"Attendance is below institutional 75% threshold (currently 62.4%)"*).
- **Personalized Action Plan**: Actionable recommendations dynamically mapped to the student's exact deficient metrics.
- **Historical Risk Timeline**: Multi-week risk and attendance trajectory charts powered by Chart.js.
- **Mentorship History**: Real-time visibility into interventions initiated by faculty mentors and outcome tracking.
- **🔮 What-If Academic Improvement Simulator**: Interactive sliders allowing students to simulate how improving attendance, submitting missed assignments, or boosting test marks reduces their risk score.

### 👨‍🏫 For Faculty & Mentors
- **Cohort Health Summary**: High-level overview cards tracking Low, Medium, and High risk headcounts, worsening risk trends, and active interventions.
- **Multi-Factor Roster Filtering & Sorting**: Filter students by risk category, department, or trend status; sort by highest risk, lowest attendance, or most missed work.
- **Student Deep-Dive Analytics**: Modal view displaying 8-week trajectories for attendance, internal marks, quiz performance, and portal engagement.
- **Targeted Intervention Management**: Log interventions (`Counselling`, `Attendance Follow-up`, `Parent/Guardian Contact`, `Extra Assignment`, `Academic Support`, `Mentor Meeting`) with automated baseline risk capture.
- **Outcome Tracking**: Automatically captures pre- and post-intervention risk scores to quantify recovery progress.

### 👨‍💼 For Institutional Administrators
- **System-wide Telemetry**: Campus-wide risk distribution and faculty workload breakdown.
- **🤖 ML Model Telemetry & Diagnostics**: Real-time display of model version, training timestamp, dataset size, Accuracy, Precision, Recall, F1-Score, ROC-AUC, and Confusion Matrix.
- **Feature Importance Ranking**: Live visualization of which features most heavily influence risk decisions.
- **User Lifecycle CRUD**: Register students, teachers, and admins with bcrypt password hashing, toggle account activation/deactivation, reset passwords, and archive accounts.
- **Security Audit Logs**: Immutable chronological record of administrative actions, user creation, logins, and status toggles.

---

## 4. System Architecture

```mermaid
graph TD
    subgraph Client Layer [Responsive Glassmorphism UI]
        S[👨‍🎓 Student Dashboard]
        T[👨‍🏫 Faculty Dashboard]
        A[👨‍💼 Admin Dashboard]
        Login[🔐 Login & Auth Portal]
    end

    subgraph Security & Middleware
        Guard[🛡️ RBAC & Session Protection]
        Val[🔍 Backend Input Validators]
        Audit[📜 Audit Logger]
    end

    subgraph Service Layer [Flask Application]
        StuSvc[Student Service & History Engine]
        TeachSvc[Faculty Service & Interventions]
        AdminSvc[User Lifecycle & Stats Service]
        SimSvc[What-If Simulation Engine]
    end

    subgraph Intelligence Layer [Machine Learning Engine]
        Model[🤖 Calibrated Classifier model.pkl]
        Meta[📄 Diagnostics model_meta.json]
        Explain[🧠 Explainable AI & Recommendations]
    end

    subgraph Data Layer [SQLite3 - eaws.db]
        DB[(users • students • academic_records<br/>interventions • audit_logs • notifications)]
    end

    S & T & A & Login --> Guard
    Guard --> Val
    Val --> StuSvc & TeachSvc & AdminSvc & SimSvc
    TeachSvc & AdminSvc --> Audit
    StuSvc & TeachSvc & SimSvc --> Explain
    Explain --> Model
    AdminSvc --> Meta
    StuSvc & TeachSvc & AdminSvc & Audit --> DB
```

---

## 5. Machine Learning Pipeline

### 5.1 8 Core Academic & Behavioral Features

| Feature Name | Type | Description | Target Impact |
|---|---|---|---|
| `attendance_pct` | Float (0–100) | Current week lecture attendance percentage | Primary eligibility driver (< 75% triggers warning) |
| `attendance_trend` | Float (-30 to +20) | Rate of change in attendance across last 3 weeks | Identifies sudden disengagement |
| `assignment_missed` | Integer (>= 0) | Total count of unsubmitted assignments | Indicator of falling behind in coursework |
| `assignment_delay_days` | Float (>= 0) | Average delay (in days) for completed submissions | Signal of procrastination or time-management distress |
| `internal_marks` | Float (0–100) | Mid-semester / internal assessment score | Primary indicator of academic comprehension |
| `quiz_score` | Float (0–100) | Continuous weekly quiz assessment score | Frequent gauge of concept mastery |
| `lms_logins` | Integer (>= 0) | Weekly Learning Management System logins | Behavioral online study engagement |
| `activity_drop` | Float (0.0–1.0) | Proportional drop in learning activity from baseline | Early burnout or personal distress indicator |

### 5.2 Model Benchmarking & Metric Priority

The system benchmarks three algorithms using stratified 80/20 train/test splits:
1. **Logistic Regression** (Standardized via `StandardScaler`)
2. **Decision Tree Classifier** (`max_depth=6`, `min_samples_leaf=4`)
3. **Random Forest Classifier** (`n_estimators=150`, `max_depth=8`)

> **Why Recall is Prioritized:**  
> In an educational early warning system, a **False Negative** (an at-risk student who is missed and fails or drops out) carries severe, irreversible consequences. A **False Positive** (a safe student receiving an extra check-in from their mentor) has virtually zero negative consequence. Therefore, model selection prioritizes **Recall**, while maintaining high **Precision** (> 90%) to prevent notification fatigue.

---

## 6. Dataset Explanation & Prototype Disclosure

> [!IMPORTANT]
> **Synthetic Prototype Data Disclosure**  
> The current machine learning dataset (`ml/students_data.csv`, 650 records) is **synthetically generated** for demonstration, research, and prototype validation purposes. It models 7 diverse behavioral archetypes (Consistent Achievers, Struggling but Diligent, Chronic Absentees, Disengaged Procrastinators, Sudden Burnout, Offline Learner Outliers, and Proxy Attendance contradictions) with realistic Gaussian noise and missing values.  
> **This model should not be assumed to have validated real-world clinical or institutional predictive accuracy without calibration on real-world institutional data.**

---

## 7. Database Schema

The database is built on SQLite (`database/eaws.db`) and structured for seamless migration to PostgreSQL in production:

1. **`users` Table**:
   - `id INTEGER PRIMARY KEY`, `name TEXT`, `username TEXT UNIQUE`, `password TEXT` (salted bcrypt hash), `role TEXT CHECK(role IN ('student','teacher','admin'))`, `is_active INTEGER DEFAULT 1`, `created_at TIMESTAMP`, `updated_at TIMESTAMP`.
2. **`students` Table**:
   - `id INTEGER PRIMARY KEY`, `user_id INTEGER UNIQUE REFERENCES users(id)`, `roll_no TEXT UNIQUE`, `department TEXT`, `semester INTEGER`, `teacher_id INTEGER REFERENCES users(id)`.
3. **`academic_records` Table**:
   - `id INTEGER PRIMARY KEY`, `student_id INTEGER REFERENCES students(id)`, `week INTEGER`, `attendance_pct REAL`, `assignment_missed INTEGER`, `assignment_delay_days REAL`, `internal_marks REAL`, `quiz_score REAL`, `lms_logins INTEGER`, `activity_drop REAL`.
4. **`interventions` Table**:
   - `id INTEGER PRIMARY KEY`, `student_id INTEGER REFERENCES students(id)`, `teacher_id INTEGER REFERENCES users(id)`, `type TEXT`, `reason TEXT`, `notes TEXT`, `status TEXT CHECK(status IN ('Pending','In Progress','Completed'))`, `risk_score_before REAL`, `risk_score_after REAL`, `created_at TIMESTAMP`, `updated_at TIMESTAMP`.
5. **`audit_logs` Table**:
   - `id INTEGER PRIMARY KEY`, `user_id INTEGER`, `user_name TEXT`, `action TEXT`, `target_type TEXT`, `target_id INTEGER`, `details TEXT`, `created_at TIMESTAMP`.
6. **`notifications` Table**:
   - `id INTEGER PRIMARY KEY`, `user_id INTEGER`, `title TEXT`, `message TEXT`, `type TEXT`, `is_read INTEGER`, `created_at TIMESTAMP`.

---

## 8. REST API Overview

| Method | Endpoint | Description | Role Required |
|---|---|---|---|
| `POST` | `/api/login` | Authenticate user & start session | Public |
| `POST` | `/api/logout` | End session & record audit log | Authenticated |
| `GET` | `/api/me` | Current session user details | Authenticated |
| `GET` | `/api/student/<uid>/profile` | Student profile & assigned faculty mentor | Student (Self) / Faculty / Admin |
| `GET` | `/api/student/<uid>/risk` | Latest risk score (0-100), level, trend & reasons | Student (Self) / Faculty / Admin |
| `GET` | `/api/student/<uid>/trend` | Multi-week performance records & timeline | Student (Self) / Faculty / Admin |
| `GET` | `/api/student/<uid>/interventions` | Student's active & completed support plans | Student (Self) / Faculty / Admin |
| `POST` | `/api/student/<uid>/simulate` | What-If Academic Simulator | Student (Self) / Faculty / Admin |
| `GET` | `/api/teacher/<tid>/students` | Assigned cohort with risk filter/sorting | Teacher / Admin |
| `GET` | `/api/teacher/<tid>/stats` | Summary KPI counts for assigned cohort | Teacher / Admin |
| `GET` | `/api/teacher/student/<uid>/full` | Full deep-dive details, timeline & support | Teacher / Admin |
| `POST` | `/api/teacher/interventions` | Record new student intervention | Teacher / Admin |
| `PUT` | `/api/teacher/interventions/<id>` | Update intervention status & outcome | Teacher / Admin |
| `GET` | `/api/admin/stats` | Campus-wide risk distribution & metrics | Admin |
| `GET` | `/api/admin/users` | List all institutional accounts | Admin |
| `POST` | `/api/admin/users` | Register new user with bcrypt credentials | Admin |
| `PUT` | `/api/admin/users/<uid>` | Update details, activate/deactivate, reset pwd | Admin |
| `DELETE`| `/api/admin/users/<uid>` | Soft-delete / archive account | Admin |
| `GET` | `/api/admin/model-info` | ML telemetry, confusion matrix & metrics | Admin |
| `GET` | `/api/admin/audit-logs` | Recent security audit trail | Admin |

---

## 9. Authentication & Cybersecurity Hardening

- **Bcrypt Password Hashing**: Passwords stored using `bcrypt` with automatic salting (work factor 12).
- **Role-Based Access Control (RBAC)**: Enforced on all backend routes via `@login_required` and `@role_required` decorators.
- **Student Data Privacy Isolation**: Students are strictly prevented from querying other students' profiles or risk scores.
- **Hardened Session Management**: HTTP-only, SameSite cookies with automatic expiration.
- **Input Validation**: Reusable backend validators reject malformed payloads, out-of-bounds numbers, and unauthorized parameters.
- **Centralized Error Handling**: Standardized JSON errors for 400, 401, 403, 404, and 500 without leaking stack traces or internal implementation details.

---

## 10. Installation & Setup

### Prerequisites
- Python 3.9+ (Python 3.10–3.13 supported)
- `pip` package manager

### Installation Steps
1. Clone the repository:
   ```bash
   git clone https://github.com/kaushallakshya71-a11y/Student-plus.git
   cd Student-plus
   ```
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Initialize / Migrate Database:
   ```bash
   python database/db.py
   ```
4. (Optional) Re-train the Machine Learning Model:
   ```bash
   python ml/generate_data.py
   python ml/train_model.py
   ```

---

## 11. Running the Project

Start the local Flask application:
```bash
python app.py
```

Access the application in your browser:
```
http://localhost:5001
```

---

## 12. Demo Credentials

The database comes pre-seeded with accounts representing each institutional role:

| Role | Username | Password | Notes |
|---|---|---|---|
| **Administrator** | `admin` | `admin123` | Full system access, ML telemetry, user CRUD, audit logs |
| **Faculty 1** | `teacher1` | `teach123` | Mentor for Computer Science students (`stu001` - `stu005`) |
| **Faculty 2** | `teacher2` | `teach123` | Mentor for Information Technology students (`stu006` - `stu010`) |
| **Student (Safe)** | `stu001` | `stu123` | Low Risk, 92% attendance, consistent performance |
| **Student (Moderate)**| `stu003` | `stu123` | Medium Risk, attendance trend declining, 2 missed assignments |
| **Student (High Risk)**| `stu004` | `stu123` | High Risk, 48% attendance, active intervention on file |

---

## 13. UI Walkthrough & Portals

- **Login Portal (`/`)**: One-click demo credential switcher and secure authentication.
- **Student Dashboard (`/student`)**: Gauge-based risk score display, personalized recommendations, multi-week performance trajectories, and interactive What-If Simulator.
- **Faculty Dashboard (`/teacher`)**: Real-time cohort vulnerability charts, filterable student roster, one-click intervention logger, and pre/post outcome tracker.
- **Administrator Dashboard (`/admin`)**: Institutional telemetry, ML diagnostic metrics, user activation toggles, password reset utilities, and security audit trail.
- **Responsive Layout**: Fluid experience across desktop, tablet, and mobile with off-canvas drawer navigation.

---

## 14. Testing

Run the automated test suite containing 40 unit and integration tests across 6 modules:
```bash
python -m unittest discover -s tests -v
```

Test coverage includes:
- `tests/test_auth.py`: Valid/invalid logins, bcrypt verification, session persistence, logout.
- `tests/test_student.py`: Student profile, risk calculation, IDOR privacy isolation between students, What-If simulation.
- `tests/test_teacher.py`: Student listing, filtering, student deep-dives, intervention creation and update.
- `tests/test_admin.py`: Institutional stats, ML telemetry endpoint, user lifecycle CRUD, audit logging.
- `tests/test_ml.py`: Synthetic dataset generator, missing value tolerance, prediction sanity, personalized recommendations.
- `tests/test_notifications.py`: In-app alert lifecycle, unread counters, mark-read validation, and notification isolation guards.

---

## 15. Limitations

1. **Synthetic Dataset**: As noted, the ML model is trained on a simulated dataset. Institutional adoption requires retraining on anonymized historical student cohorts.
2. **Snapshot Ingestion**: Academic records are currently loaded per week. Real-time per-lecture attendance requires direct integration with campus biometric or LMS webhooks.
3. **Communication Gateway**: Notifications are recorded in-app. SMS or WhatsApp alert dispatch requires integration with Twilio or institutional SMTP servers.

---

## 16. Future Scope

1. **LMS Webhook Integrations**: Native Canvas, Moodle, and Google Classroom LTI integrations for automated attendance and grade ingestion.
2. **Deep Learning Sequential Modeling (LSTM)**: Recurrent neural networks to model sequential multi-semester trajectories.
3. **Automated WhatsApp / Email Gateways**: Automated threshold-triggered alert dispatches to parents and advisors.
4. **Mobile Native Application**: Flutter/React Native wrapper connecting to EAWS REST APIs.
