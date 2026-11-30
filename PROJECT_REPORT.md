# 🎓 PROJECT REPORT: Student Plus
### **AI-Powered Early Academic Warning System (EAWS) & Intervention Tracking Platform**

---

| **Document Type** | Comprehensive Project Status & Technical Report |
| :--- | :--- |
| **Project Name** | **Student Plus** *(Early Academic Warning System - EAWS)* |
| **System Architecture** | Full-Stack Web App (Flask + SQLite + Chart.js) with Embedded ML Pipeline |
| **Target Audience** | Academic Institutions, Faculty Mentors, Students, Academic Administrators |
| **Status** | Fully Functional Prototype / Production-Ready Architecture |
| **Report Date** | September 2026 |

---

## 1. Executive Summary & Objective

In traditional educational institutions, student evaluation is retrospective: mid-semester or final exam scores arrive too late for effective remediation. When a student fails or enters academic probation, the institutional and personal cost is already incurred.

**Student Plus** solves this problem proactively. It is an end-to-end, AI-powered academic intelligence and intervention platform that continuously tracks academic, behavioral, and engagement telemetry (such as lecture attendance trends, assignment delays, LMS portal logins, and quiz scores). It identifies at-risk students weeks in advance and provides:
1. **Explainable Risk Scoring (0–100%)** without opaque "black box" decisions.
2. **Personalized Action Plans** tailored to each student's deficiency metrics.
3. **Structured Intervention Tracking** for faculty mentors (counseling, parent meetings, extra assignments) with baseline and outcome progress measurement.
4. **"What-If" Academic Simulations** allowing students to visualize how behavioral changes directly impact their risk level.

---

## 2. Core Modules & User Portals

### 👨‍🎓 2.1 Student Portal (`/student`)
Designed to empower students rather than penalize them:
- **Calibrated Risk Gauge**: Dynamic circular visual meter displaying Risk Score (0–100%), categorical level (**Low < 40%**, **Medium 40–64%**, **High ≥ 65%**), and trajectory (*Improving*, *Stable*, *Worsening*).
- **Explainable "Why am I at risk?" Engine**: Plain-language explanations of exact risk drivers (e.g., *"Attendance is 62.4% — below the institutional 75% threshold"*, *"Assignments submitted an average of 4.8 days late"*).
- **Personalized Recommendations**: Dynamically generated actionable study plans mapped to weak indicators.
- **🔮 What-If Academic Improvement Simulator**: Real-time interactive sliders allowing students to simulate what happens if they attend more classes, submit pending assignments, or score higher in upcoming tests.
- **Historical Trajectory Charts**: 8-week visual timeline of attendance and risk trends powered by Chart.js.
- **Mentorship Log**: Transparency into active support plans initiated by assigned faculty mentors.

### 👨‍🏫 2.2 Faculty / Mentor Portal (`/teacher`)
Equips educators with actionable cohort intelligence:
- **Cohort Health Overview**: Metric cards showing headcount for Low, Medium, High risk, students with worsening trajectories, and pending interventions.
- **Smart Roster & Filtering**: Real-time filtering by risk category, department, or sorting by highest risk, lowest attendance, or most missed assignments.
- **Student Deep-Dive Analytics**: 8-week multi-metric trend inspection (attendance, internal exams, quiz performance, and LMS logins).
- **Intervention Lifecycle Management**: Fast logging of interventions (`Counselling`, `Attendance Follow-up`, `Parent/Guardian Contact`, `Extra Assignment`, `Academic Support`, `Mentor Meeting`) with automated capture of pre-intervention baseline risk.
- **Outcome Quantification**: Tracking post-intervention risk scores to measure whether the remediation was successful.

### 👨‍💼 2.3 Institutional Administrator Portal (`/admin`)
Provides governance, institutional analytics, and system telemetry:
- **Campus-Wide Analytics**: Aggregate risk distribution, departmental breakdown, and faculty caseload tracking.
- **🤖 Live Machine Learning Telemetry & Diagnostics**: Real-time inspection of active ML model metadata, training timestamp, Accuracy, Precision, Recall, F1-Score, ROC-AUC curve metrics, and Confusion Matrix.
- **Feature Importance Ranking**: Visual ranking showing which indicators (e.g., Attendance vs. Assignment Delays) most heavily drive risk classification.
- **User Lifecycle Management (CRUD)**: Create, view, update, activate/deactivate, and archive students, faculty, and admins with automated bcrypt password hashing.
- **Security Audit Logs**: Immutable chronological record of logins, role updates, account changes, and system operations.

---

## 3. Machine Learning Architecture

### 3.1 Feature Engineering (8 Core Academic & Behavioral Signals)
The ML pipeline computes 8 normalized indicators per student:

| # | Feature Key | Data Type | Description | Target Impact on Risk |
|---|---|---|---|---|
| 1 | `attendance_pct` | Float (0–100) | Current lecture attendance percentage | Primary driver; < 75% triggers critical alert |
| 2 | `attendance_trend` | Float (-30 to +20) | Attendance rate of change across last 3 weeks | Detects sudden disengagement |
| 3 | `assignment_missed` | Integer (≥ 0) | Cumulative count of unsubmitted assignments | Direct indicator of coursework backlog |
| 4 | `assignment_delay_days`| Float (≥ 0) | Average delay (in days) for submitted work | Signal of procrastination or time management strain |
| 5 | `internal_marks` | Float (0–100) | Mid-term / periodic internal assessment score | Core academic aptitude and understanding |
| 6 | `quiz_score` | Float (0–100) | Continuous weekly quiz / test marks | Real-time gauge of short-term concept mastery |
| 7 | `lms_logins` | Integer (≥ 0) | Weekly platform / LMS portal logins | Digital study engagement |
| 8 | `activity_drop` | Float (0.0–1.0) | Proportional drop in activity from baseline | Leading indicator of sudden burnout or distress |

### 3.2 Model Selection & Benchmarking
The system evaluates multiple supervised classification algorithms:
1. **Logistic Regression** (Standardized via `StandardScaler`)
2. **Decision Tree Classifier** (`max_depth=6`, `min_samples_leaf=4`)
3. **Random Forest Classifier** (`n_estimators=150`, `max_depth=8`)

> **Why Recall is Prioritized over Simple Accuracy:**  
> In an Early Warning System, a **False Negative** (missing a student who ends up failing or dropping out) has irreversible academic consequences. A **False Positive** (a safe student receiving an extra supportive check-in) carries minimal downside. Therefore, the pipeline automatically selects and tunes the model to optimize **Recall** while maintaining strong Precision (> 90%).

### 3.3 Explainable AI (XAI) Engine
Rather than presenting raw probabilities, the system uses an explainability layer that maps model coefficients/feature importances to individual student z-scores, generating plain-text institutional recommendations.

---

## 4. Technical Architecture & Tech Stack

```mermaid
graph TD
    subgraph Frontend [Modern Glassmorphism UI]
        SP[👨‍🎓 Student Dashboard]
        TP[👨‍🏫 Faculty Dashboard]
        AP[👨‍💼 Admin Dashboard]
        LP[🔐 Auth & Demo Portal]
    end

    subgraph Security & Middleware
        AuthGuard[🛡️ Session & RBAC Auth]
        Validator[🔍 Request Validators]
        AuditLog[📜 Audit Logger]
    end

    subgraph Backend Services [Python / Flask]
        StuSvc[Student Service & History Engine]
        TeachSvc[Teacher & Intervention Service]
        AdminSvc[User Management & Analytics]
        SimSvc[What-If Simulation Engine]
    end

    subgraph Machine Learning Engine
        PKL[🤖 Calibrated Classifier model.pkl]
        Meta[📄 Diagnostics model_meta.json]
        XAI[🧠 Explainability & Guidance Engine]
    end

    subgraph Persistence Layer [SQLite Database]
        DB[(database/eaws.db)]
    end

    Frontend --> AuthGuard
    AuthGuard --> Validator
    Validator --> StuSvc & TeachSvc & AdminSvc & SimSvc
    TeachSvc & AdminSvc --> AuditLog
    StuSvc & TeachSvc & SimSvc --> XAI
    XAI --> PKL
    AdminSvc --> Meta
    StuSvc & TeachSvc & AdminSvc & AuditLog --> DB
```

### Complete Tech Stack:
- **Backend:** Python 3.9+, Flask, Flask-CORS, Werkzeug
- **Machine Learning & Data Science:** Scikit-Learn, Pandas, NumPy, Joblib
- **Database:** SQLite 3 (`database/eaws.db`) with schema migration and relational foreign keys
- **Security & Cryptography:** Bcrypt salted password hashing, Role-Based Access Control (RBAC), HTTP-only secure session cookies, input validation
- **Frontend:** HTML5, CSS3 (Custom Glassmorphism Dark/Light Theme Engine), Vanilla JavaScript, Chart.js (multi-axis responsive charts)

---

## 5. Database Schema & Tables

The SQLite database (`database/eaws.db`) includes 6 relational tables:

1. **`users`**:
   - `id`, `name`, `username` (UNIQUE), `password` (bcrypt hash), `role` (`student`/`teacher`/`admin`), `is_active`, `created_at`, `updated_at`.
2. **`students`**:
   - `id`, `user_id` (FK -> `users.id`), `roll_no` (UNIQUE), `department`, `semester`, `teacher_id` (FK -> `users.id`).
3. **`academic_records`**:
   - `id`, `student_id` (FK -> `students.id`), `week` (1 to 8), `attendance_pct`, `assignment_missed`, `assignment_delay_days`, `internal_marks`, `quiz_score`, `lms_logins`, `activity_drop`.
4. **`interventions`**:
   - `id`, `student_id`, `teacher_id`, `type`, `reason`, `notes`, `status` (`Pending`, `In Progress`, `Completed`), `risk_score_before`, `risk_score_after`, `created_at`, `updated_at`.
5. **`audit_logs`**:
   - `id`, `user_id`, `user_name`, `action`, `target_type`, `target_id`, `details`, `created_at`.
6. **`notifications`**:
   - `id`, `user_id`, `title`, `message`, `type`, `is_read`, `created_at`.

---

## 6. REST API Endpoints Overview

| Method | Endpoint | Description | Access Role |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/login` | Authenticate credentials and create session | Public |
| `POST` | `/api/logout` | Terminate session and write audit log | Authenticated |
| `GET` | `/api/me` | Retrieve active session details | Authenticated |
| `GET` | `/api/student/<uid>/profile` | Basic student data & assigned mentor | Student / Mentor / Admin |
| `GET` | `/api/student/<uid>/risk` | Real-time risk score, level, trend & reasons | Student / Mentor / Admin |
| `GET` | `/api/student/<uid>/trend` | Multi-week performance history for charts | Student / Mentor / Admin |
| `GET` | `/api/student/<uid>/interventions`| List of faculty interventions for student | Student / Mentor / Admin |
| `POST` | `/api/student/<uid>/simulate` | What-If simulation engine | Student / Mentor / Admin |
| `GET` | `/api/teacher/<tid>/students` | Assigned cohort with risk sorting/filtering | Faculty / Admin |
| `GET` | `/api/teacher/<tid>/stats` | Summary KPI cards for cohort | Faculty / Admin |
| `GET` | `/api/teacher/student/<uid>/full`| Complete student deep-dive trajectory | Faculty / Admin |
| `POST` | `/api/teacher/interventions` | Log new intervention record | Faculty / Admin |
| `PUT` | `/api/teacher/interventions/<id>` | Update intervention status and outcome | Faculty / Admin |
| `GET` | `/api/admin/stats` | Campus-wide risk distribution | Admin |
| `GET` | `/api/admin/users` | List institutional accounts | Admin |
| `POST` | `/api/admin/users` | Register new user with bcrypt hashing | Admin |
| `PUT` | `/api/admin/users/<uid>` | Edit user, toggle status, reset password | Admin |
| `DELETE`| `/api/admin/users/<uid>` | Soft-delete / archive account | Admin |
| `GET` | `/api/admin/model-info` | ML telemetry, confusion matrix & metrics | Admin |
| `GET` | `/api/admin/audit-logs` | Security audit trail logs | Admin |

---

## 7. Current Project Status & Completed Deliverables (Till Now)

| Component | Status | Details |
| :--- | :---: | :--- |
| **Backend & Architecture** | ✅ **Done** | Modular Flask app with blueprints, secure session management, and RBAC guards. |
| **Database & Migrations** | ✅ **Done** | SQLite database with 6 tables, relations, and 8-week seed data for 10 students. |
| **Machine Learning Engine** | ✅ **Done** | Data generator (`ml/generate_data.py`), model trainer (`ml/train_model.py`), saved model & metadata. |
| **Explainable AI (XAI)** | ✅ **Done** | Dynamic human-readable reason generator translating risk scores into plain English advice. |
| **What-If Scenario Simulator** | ✅ **Done** | Interactive slider API enabling students to test improvement scenarios. |
| **Student Dashboard** | ✅ **Done** | Circular gauge, risk status, trend charts, action plan, and simulation tab. |
| **Faculty Dashboard** | ✅ **Done** | Cohort health KPI cards, filterable student roster, deep-dive modal, and intervention tracking. |
| **Admin Dashboard** | ✅ **Done** | Campus analytics, full user CRUD, security audit logs, and live ML model telemetry. |
| **Automated Testing Suite** | ✅ **Done** | 25 unit and integration tests covering auth, student, teacher, admin, and ML pipelines. |
| **UI / UX & Theme Engine** | ✅ **Done** | Responsive Glassmorphism design with Dark/Light theme toggle and mobile navigation drawer. |

---

## 8. Verification & Test Suite

The project includes an automated test suite across 5 test modules:
```bash
python -m unittest discover -s tests -v
```
- **`tests/test_auth.py`**: Authentication, session lifecycle, bcrypt hashing, unauthorized access denial.
- **`tests/test_student.py`**: Student profile retrieval, risk calculation, student isolation privacy, simulation endpoint.
- **`tests/test_teacher.py`**: Cohort listing, risk filtering, deep-dive inspection, intervention CRUD.
- **`tests/test_admin.py`**: System statistics, user CRUD, audit logs, model metadata diagnostics.
- **`tests/test_ml.py`**: Data generation, feature scaling, inference sanity, recommendation generation.

---

## 9. Quick Start & Demo Credentials

### How to Run:
```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the application
python app.py

# 3. Open in browser
http://localhost:5001
```

### Pre-Configured Demo Accounts:
| Role | Username | Password | Notes |
|---|---|---|---|
| **Admin** | `admin` | `admin123` | Full administrative control & ML telemetry |
| **Faculty 1** | `teacher1` | `teach123` | Mentor for Computer Science students |
| **Faculty 2** | `teacher2` | `teach123` | Mentor for Information Technology students |
| **Student (Safe)** | `stu001` | `stu123` | Low Risk, 92% attendance |
| **Student (Moderate)**| `stu003` | `stu123` | Medium Risk, declining attendance trend |
| **Student (High Risk)**| `stu004` | `stu123` | High Risk, 48% attendance, active intervention |

---

## 10. Limitations & Future Roadmap

1. **Real-World Institutional Calibration**: Currently trained on a synthetic dataset (650 records with realistic archetypes). Institutional deployment requires calibration on historical institutional student data.
2. **Automated Alert Gateways**: Future scope includes automated WhatsApp and Email notifications to parents and academic advisors when a student enters the High Risk zone.
3. **LMS Webhook Synchronization**: Direct integration with Google Classroom, Canvas, or Moodle APIs for real-time automatic attendance and assignment grade ingestion.
4. **Sequential Deep Learning (LSTM)**: Evolution from single-snapshot classification to recurrent sequential neural networks for multi-semester trajectory predictions.
5. **Mobile Native Application**: Developing Flutter / React Native mobile apps for real-time push notifications on student smartphones.

---
*Report generated for Student Plus (EAWS) • Project Documentation.*
