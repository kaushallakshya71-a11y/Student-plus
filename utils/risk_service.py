"""
Risk Calculation & Explainability Service for EAWS.
Centralizes ML inference, explanation generation, personalized recommendations,
historical trajectory tracking, and what-if scenario simulations.
"""
import os
import joblib
import numpy as np
import pandas as pd

ML_MODEL_PATH = os.path.join(os.path.dirname(__file__), '..', 'ml', 'model.pkl')
_CACHED_MODEL_PAYLOAD = None
FEATURE_COLUMNS = [
    'attendance_pct', 'attendance_trend', 'assignment_missed',
    'assignment_delay_days', 'internal_marks', 'quiz_score',
    'lms_logins', 'activity_drop'
]

def get_model_payload():
    """Lazy-load and cache the serialized ML model payload."""
    global _CACHED_MODEL_PAYLOAD
    if _CACHED_MODEL_PAYLOAD is None and os.path.exists(ML_MODEL_PATH):
        try:
            _CACHED_MODEL_PAYLOAD = joblib.load(ML_MODEL_PATH)
        except Exception as e:
            print(f"[ML SERVICE ERROR] Failed to load model from {ML_MODEL_PATH}: {e}")
            _CACHED_MODEL_PAYLOAD = None
    return _CACHED_MODEL_PAYLOAD

def compute_risk(record: dict):
    """
    Computes calibrated Risk Score (0-100), Risk Level (Low/Medium/High),
    human-readable non-jargony risk reasons, and personalized recommendations.
    """
    payload = get_model_payload()
    if payload is None:
        # Graceful fallback heuristic if model file is missing
        att = record.get('attendance_pct', 75)
        marks = record.get('internal_marks', 60)
        missed = record.get('assignment_missed', 0)
        score = round(max(0, min(100, 100 - (att * 0.45 + marks * 0.40 - missed * 5))), 1)
        cat = 'High' if score >= 65 else ('Medium' if score >= 40 else 'Low')
        return score, cat, ["Model fallback calculation in use"], ["Consult faculty mentor"]

    model       = payload['model']
    scaler      = payload.get('scaler')
    imputer     = payload.get('imputer')
    needs_scale = payload.get('needs_scale', False)

    # High-performance NumPy feature vector mapped with feature names to satisfy scikit-learn
    raw_vec = np.array([[
        float(record.get('attendance_pct', 75.0)),
        float(record.get('attendance_trend', 0.0)),
        float(record.get('assignment_missed', 0)),
        float(record.get('assignment_delay_days', 0.0)),
        float(record.get('internal_marks', 60.0)),
        float(record.get('quiz_score', 60.0)),
        float(record.get('lms_logins', 10)),
        float(record.get('activity_drop', 0.1)),
    ]], dtype=np.float64)
    raw_df = pd.DataFrame(raw_vec, columns=FEATURE_COLUMNS)

    if imputer is not None:
        raw_feats = pd.DataFrame(imputer.transform(raw_df), columns=FEATURE_COLUMNS)
    else:
        raw_feats = raw_df

    eval_feats = scaler.transform(raw_feats) if (needs_scale and scaler is not None) else raw_feats

    # Model inference
    try:
        proba = model.predict_proba(eval_feats)[0][1]
    except Exception:
        # Fallback to decision function or prediction
        pred = model.predict(eval_feats)[0]
        proba = 0.85 if pred == 1 else 0.20

    score = round(float(proba * 100), 1)


    # Risk level categorization
    if score >= 65.0:
        category = 'High'
    elif score >= 40.0:
        category = 'Medium'
    else:
        category = 'Low'

    # Explainable AI: Generate simple, human-understandable reasons
    reasons = []
    att       = float(record.get('attendance_pct', 100))
    trend     = float(record.get('attendance_trend', 0))
    missed    = int(record.get('assignment_missed', 0))
    delay     = float(record.get('assignment_delay_days', 0))
    marks     = float(record.get('internal_marks', 100))
    quiz      = float(record.get('quiz_score', 100))
    logins    = int(record.get('lms_logins', 15))
    drop      = float(record.get('activity_drop', 0))

    if att < 75.0:
        reasons.append(f"Attendance is below the institutional 75% threshold (currently {att:.1f}%)")
    if trend < -4.0:
        reasons.append(f"Attendance is showing a downward trend ({trend:+.1f}% over recent weeks)")
    if missed >= 2:
        reasons.append(f"{missed} course assignments have not been submitted")
    if delay >= 3.0:
        reasons.append(f"Assignments submitted with an average delay of {delay:.1f} days")
    if marks < 50.0:
        reasons.append(f"Internal assessment score is below passing standard ({marks:.1f}/100)")
    if quiz < 50.0:
        reasons.append(f"Quiz scores indicate conceptual difficulty ({quiz:.1f}/100)")
    if logins < 6:
        reasons.append(f"Low LMS learning portal engagement (only {logins} logins recorded)")
    if drop >= 0.40:
        reasons.append("Recent sharp drop in academic activity and platform engagement")

    if not reasons:
        reasons = ["Academic metrics and engagement are currently on track and within safe thresholds."]

    # Weakness-specific personalized recommendations
    suggestions = generate_personalized_recommendations(record, category)

    return score, category, reasons, suggestions

def generate_personalized_recommendations(record: dict, category: str) -> list:
    """
    Generates tailored, action-oriented recommendations directly targeting
    the student's specific academic weak points rather than generic text.
    """
    actions = []
    att       = float(record.get('attendance_pct', 100))
    missed    = int(record.get('assignment_missed', 0))
    delay     = float(record.get('assignment_delay_days', 0))
    marks     = float(record.get('internal_marks', 100))
    quiz      = float(record.get('quiz_score', 100))
    logins    = int(record.get('lms_logins', 15))

    if att < 75.0:
        actions.append("📅 Maintain 100% attendance in the upcoming 2 weeks to recover eligibility.")
    if missed > 0 or delay > 3.0:
        actions.append("📝 Consult faculty advisor to submit missed assignments for partial credit.")
    if marks < 50.0 or quiz < 50.0:
        actions.append("📚 Attend departmental remedial tutoring and subject doubt-clearing sessions.")
    if logins < 6:
        actions.append("💻 Complete weekly assigned LMS reading modules and chapter quizzes.")

    # Category-based institutional support
    if category == 'High':
        actions.insert(0, "🚨 Schedule an urgent 1-on-1 counseling session with your assigned faculty mentor.")
        actions.append("👥 Form a structured daily study plan with peer study support groups.")
    elif category == 'Medium':
        actions.append("🎯 Meet with course instructors during office hours for guidance on upcoming tests.")
    else:
        if not actions:
            actions = [
                "🌟 Excellent progress! Continue your consistent study and attendance routine.",
                "📖 Consider participating in peer tutoring to reinforce core concept mastery.",
                "🏆 Explore advanced elective modules and certification opportunities."
            ]

    return actions

def get_student_academic_history(student_db_id: int, db):
    """
    Retrieves all weekly academic records for a student, computes historical risk
    trajectory, and calculates the overall risk trajectory direction.
    """
    rows = db.execute("""
        SELECT * FROM academic_records WHERE student_id=? ORDER BY week ASC
    """, (student_db_id,)).fetchall()

    if not rows:
        return {
            'records': [],
            'timeline': [],
            'current_risk_score': 0,
            'current_risk_category': 'Unknown',
            'trend_status': 'Stable',
            'reasons': [],
            'recommendations': []
        }

    history_records = [dict(r) for r in rows]
    timeline = []

    # Compute risk for each historical week
    for idx, rec in enumerate(history_records):
        # Compute 3-week attendance trend for this point in time
        if idx >= 2:
            rec['attendance_trend'] = rec['attendance_pct'] - history_records[idx - 2]['attendance_pct']
        elif idx == 1:
            rec['attendance_trend'] = rec['attendance_pct'] - history_records[0]['attendance_pct']
        else:
            rec['attendance_trend'] = 0.0

        score, cat, reasons, sugg = compute_risk(rec)
        timeline.append({
            'week': rec['week'],
            'attendance_pct': rec['attendance_pct'],
            'internal_marks': rec['internal_marks'],
            'quiz_score': rec['quiz_score'],
            'assignment_missed': rec['assignment_missed'],
            'lms_logins': rec['lms_logins'],
            'risk_score': score,
            'risk_category': cat,
        })

    # Latest status
    latest_item = timeline[-1]
    latest_score = latest_item['risk_score']
    latest_cat   = latest_item['risk_category']

    # Determine trend status (Comparing latest week vs 2 weeks prior)
    if len(timeline) >= 3:
        baseline_score = timeline[-3]['risk_score']
        delta = latest_score - baseline_score
        if delta <= -5.0:
            trend_status = 'Improving'
        elif delta >= 5.0:
            trend_status = 'Worsening'
        else:
            trend_status = 'Stable'
    elif len(timeline) >= 2:
        delta = latest_score - timeline[0]['risk_score']
        if delta <= -4.0:
            trend_status = 'Improving'
        elif delta >= 4.0:
            trend_status = 'Worsening'
        else:
            trend_status = 'Stable'
    else:
        trend_status = 'Stable'

    # Get reasons & suggestions for the latest state
    _, _, latest_reasons, latest_suggestions = compute_risk(history_records[-1])

    return {
        'records': history_records,
        'timeline': timeline,
        'current_risk_score': latest_score,
        'current_risk_category': latest_cat,
        'trend_status': trend_status,
        'latest_record': history_records[-1],
        'reasons': latest_reasons,
        'recommendations': latest_suggestions
    }

def simulate_scenario(baseline_record: dict, adjustments: dict):
    """
    Simulates a 'What-If' academic improvement scenario.
    Applies user adjustments to baseline parameters and computes projected risk score.
    """
    simulated_record = dict(baseline_record)

    # Overlay adjusted fields if provided
    for key in ['attendance_pct', 'attendance_trend', 'assignment_missed',
                'assignment_delay_days', 'internal_marks', 'quiz_score',
                'lms_logins', 'activity_drop']:
        if key in adjustments and adjustments[key] is not None:
            try:
                simulated_record[key] = float(adjustments[key])
            except (ValueError, TypeError):
                pass

    baseline_score, baseline_cat, _, _ = compute_risk(baseline_record)
    scenario_score, scenario_cat, scenario_reasons, scenario_sugg = compute_risk(simulated_record)

    improvement_points = round(baseline_score - scenario_score, 1)

    return {
        'baseline_score': baseline_score,
        'baseline_category': baseline_cat,
        'scenario_score': scenario_score,
        'scenario_category': scenario_cat,
        'improvement_points': improvement_points,
        'scenario_reasons': scenario_reasons,
        'scenario_recommendations': scenario_sugg,
        'disclaimer': (
            "NOTICE: This is a statistical model-based scenario estimate for educational planning. "
            "It does NOT guarantee future academic grades or performance outcomes."
        )
    }
