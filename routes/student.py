"""
Student Routes for EAWS.
Provides secure student profile, explainable risk assessment, historical timeline,
intervention viewing, and What-If academic scenario simulation.
Protected by RBAC and Student Data Privacy Isolation.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Blueprint, jsonify, session, request
from database.db import get_db
from utils.security import login_required, student_access_guard
from utils.validators import validate_simulation_payload
from utils.risk_service import (
    compute_risk, get_student_academic_history, simulate_scenario
)

student_bp = Blueprint('student', __name__)

@student_bp.route('/api/student/<int:uid>/profile', methods=['GET'])
@login_required
def get_profile(uid):
    if not student_access_guard(uid):
        return jsonify({'error': 'Forbidden: You cannot access another student\'s private profile.'}), 403

    db = get_db()
    user = db.execute("SELECT id, name, username, role FROM users WHERE id=?", (uid,)).fetchone()
    stu  = db.execute("SELECT * FROM students WHERE user_id=?", (uid,)).fetchone()

    if not user or not stu:
        db.close()
        return jsonify({'error': 'Student profile not found'}), 404

    teacher = db.execute("SELECT name FROM users WHERE id=?", (stu['teacher_id'],)).fetchone()
    db.close()

    return jsonify({
        'id':         user['id'],
        'student_id': stu['id'],
        'name':       user['name'],
        'username':   user['username'],
        'roll_no':    stu['roll_no'],
        'department': stu['department'],
        'semester':   stu['semester'],
        'teacher':    teacher['name'] if teacher else 'Assigned Faculty',
    })

@student_bp.route('/api/student/<int:uid>/risk', methods=['GET'])
@login_required
def get_risk(uid):
    if not student_access_guard(uid):
        return jsonify({'error': 'Forbidden: You cannot access another student\'s risk data.'}), 403

    db = get_db()
    stu = db.execute("SELECT id FROM students WHERE user_id=?", (uid,)).fetchone()
    if not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    history_data = get_student_academic_history(stu['id'], db)
    db.close()

    if not history_data['records']:
        return jsonify({'error': 'No academic records found for this student'}), 404

    return jsonify({
        'risk_score':          history_data['current_risk_score'],
        'risk_category':       history_data['current_risk_category'],
        'trend_status':        history_data['trend_status'],
        'reasons':             history_data['reasons'],
        'recommendations':     history_data['recommendations'],
        'latest_record':       history_data['latest_record'],
        'disclaimer':          (
            "Model-based risk indicator calculated from multi-factor academic patterns. "
            "It is intended as an early advisory guide, not an immutable prediction."
        )
    })

@student_bp.route('/api/student/<int:uid>/trend', methods=['GET'])
@login_required
def get_trend(uid):
    if not student_access_guard(uid):
        return jsonify({'error': 'Forbidden: You cannot access another student\'s trend records.'}), 403

    db = get_db()
    stu = db.execute("SELECT id FROM students WHERE user_id=?", (uid,)).fetchone()
    if not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    history_data = get_student_academic_history(stu['id'], db)
    db.close()

    return jsonify({
        'timeline':     history_data['timeline'],
        'records':      history_data['records'],
        'trend_status': history_data['trend_status'],
    })

@student_bp.route('/api/student/<int:uid>/interventions', methods=['GET'])
@login_required
def get_student_interventions(uid):
    """View active and past interventions logged for this student."""
    if not student_access_guard(uid):
        return jsonify({'error': 'Forbidden: You cannot view another student\'s interventions.'}), 403

    db = get_db()
    stu = db.execute("SELECT id FROM students WHERE user_id=?", (uid,)).fetchone()
    if not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    rows = db.execute("""
        SELECT i.*, u.name as teacher_name
        FROM interventions i
        JOIN users u ON i.teacher_id = u.id
        WHERE i.student_id = ?
        ORDER BY i.created_at DESC
    """, (stu['id'],)).fetchall()
    db.close()

    interventions = []
    for r in rows:
        item = dict(r)
        # Outcome tracking comparison
        before = item.get('risk_score_before')
        after = item.get('risk_score_after')
        if before is not None and after is not None:
            delta = round(before - after, 1)
            item['outcome_delta'] = delta
            item['outcome_label'] = 'Improving' if delta > 2 else ('Worsening' if delta < -2 else 'Stable')
        else:
            item['outcome_delta'] = None
            item['outcome_label'] = 'In Progress' if item['status'] != 'Completed' else 'Unchanged'
        interventions.append(item)

    return jsonify(interventions)

@student_bp.route('/api/student/<int:uid>/simulate', methods=['POST'])
@login_required
def simulate_student(uid):
    """What-If Academic Improvement Simulator for student or mentor."""
    if not student_access_guard(uid):
        return jsonify({'error': 'Forbidden: Access denied'}), 403

    payload = request.get_json(silent=True) or {}
    is_valid, errors = validate_simulation_payload(payload)
    if not is_valid:
        return jsonify({'error': 'Validation error', 'details': errors}), 400

    db = get_db()
    stu = db.execute("SELECT id FROM students WHERE user_id=?", (uid,)).fetchone()
    if not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    history_data = get_student_academic_history(stu['id'], db)
    db.close()

    if not history_data['records']:
        return jsonify({'error': 'No baseline record available for simulation'}), 404

    baseline = history_data['latest_record']
    sim_result = simulate_scenario(baseline, payload)
    return jsonify(sim_result)
