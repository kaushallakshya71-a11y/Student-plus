"""
Teacher Routes for EAWS.
Provides class risk monitoring, filtering, multi-metric sorting,
student deep-dive analytics, intervention logging, and outcome tracking.
Protected by Role-Based Access Control (Teacher & Admin).
"""
import os, sys, csv, io
from datetime import datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from flask import Blueprint, jsonify, session, request, Response
from database.db import get_db
from utils.security import login_required, role_required
from utils.validators import validate_intervention_payload
from utils.audit import log_audit
from routes.notifications import add_notification
from utils.risk_service import (
    compute_risk, get_student_academic_history, generate_personalized_recommendations
)

teacher_bp = Blueprint('teacher', __name__)

@teacher_bp.route('/api/teacher/<int:tid>/students', methods=['GET'])
@login_required
@role_required(['teacher', 'admin'])
def get_students(tid):
    """
    Get all students for a teacher with risk scores, trend direction,
    and filter/sort capabilities.
    """
    # Authorization: teachers can only view their own assigned roster unless admin
    current_uid = session.get('user_id')
    current_role = session.get('role')
    if current_role == 'teacher' and current_uid != tid:
        return jsonify({'error': 'Forbidden: You can only view your own student roster.'}), 403

    db = get_db()
    if current_role == 'admin':
        # Admin can view all students or filter by teacher
        students_query = """
            SELECT u.id, u.name, u.username, s.roll_no, s.department, s.semester, s.id as sid, s.teacher_id
            FROM students s
            JOIN users u ON s.user_id = u.id
        """
        students = db.execute(students_query).fetchall()
    else:
        students_query = """
            SELECT u.id, u.name, u.username, s.roll_no, s.department, s.semester, s.id as sid, s.teacher_id
            FROM students s
            JOIN users u ON s.user_id = u.id
            WHERE s.teacher_id = ?
        """
        students = db.execute(students_query, (tid,)).fetchall()

    result = []
    for stu in students:
        history = get_student_academic_history(stu['sid'], db)
        latest = history['latest_record'] if history['records'] else None

        # Check active intervention status
        active_int = db.execute("""
            SELECT status, type FROM interventions
            WHERE student_id = ? ORDER BY created_at DESC LIMIT 1
        """, (stu['sid'],)).fetchone()

        int_status = active_int['status'] if active_int else 'None'
        int_type   = active_int['type'] if active_int else None

        result.append({
            'id':                  stu['id'],
            'student_id':          stu['sid'],
            'name':                stu['name'],
            'username':            stu['username'],
            'roll_no':             stu['roll_no'],
            'department':          stu['department'],
            'semester':            stu['semester'],
            'risk_score':          history['current_risk_score'],
            'risk_category':       history['current_risk_category'],
            'trend_status':        history['trend_status'],
            'top_reason':          history['reasons'][0] if history['reasons'] else 'Metrics on track',
            'latest_attendance':   latest['attendance_pct'] if latest else None,
            'latest_marks':        latest['internal_marks'] if latest else None,
            'latest_quiz':         latest['quiz_score'] if latest else None,
            'assignment_missed':   latest['assignment_missed'] if latest else 0,
            'intervention_status': int_status,
            'intervention_type':   int_type,
        })
    db.close()

    # Query Parameter Filtering
    risk_filter  = request.args.get('risk_level')
    dept_filter  = request.args.get('dept')
    trend_filter = request.args.get('trend')
    sort_by      = request.args.get('sort_by', 'risk_desc')

    if risk_filter:
        result = [s for s in result if s['risk_category'].lower() == risk_filter.lower()]
    if dept_filter:
        result = [s for s in result if s['department'].lower() == dept_filter.lower()]
    if trend_filter:
        result = [s for s in result if s['trend_status'].lower() == trend_filter.lower()]

    # Sorting
    if sort_by == 'risk_desc':
        result.sort(key=lambda x: x['risk_score'], reverse=True)
    elif sort_by == 'risk_asc':
        result.sort(key=lambda x: x['risk_score'])
    elif sort_by == 'attendance_asc':
        result.sort(key=lambda x: (x['latest_attendance'] if x['latest_attendance'] is not None else 100))
    elif sort_by == 'missed_desc':
        result.sort(key=lambda x: x['assignment_missed'], reverse=True)
    elif sort_by == 'name':
        result.sort(key=lambda x: x['name'])

    return jsonify(result)

@teacher_bp.route('/api/teacher/student/<int:uid>/full', methods=['GET'])
@login_required
@role_required(['teacher', 'admin'])
def student_full(uid):
    """Detailed student view with multi-week trend, explanations, and intervention history."""
    db = get_db()
    user = db.execute("SELECT id, name, username, role FROM users WHERE id=?", (uid,)).fetchone()
    stu  = db.execute("SELECT * FROM students WHERE user_id=?", (uid,)).fetchone()
    if not user or not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    history = get_student_academic_history(stu['id'], db)

    # Interventions for this student
    interventions_raw = db.execute("""
        SELECT i.*, u.name as teacher_name
        FROM interventions i
        JOIN users u ON i.teacher_id = u.id
        WHERE i.student_id = ?
        ORDER BY i.created_at DESC
    """, (stu['id'],)).fetchall()
    db.close()

    interventions = [dict(r) for r in interventions_raw]

    return jsonify({
        'profile': {
            'id':         user['id'],
            'student_id': stu['id'],
            'name':       user['name'],
            'roll_no':    stu['roll_no'],
            'department': stu['department'],
            'semester':   stu['semester'],
        },
        'risk': {
            'score':          history['current_risk_score'],
            'category':       history['current_risk_category'],
            'trend':          history['trend_status'],
            'reasons':        history['reasons'],
            'recommendations': history['recommendations'],
        },
        'timeline': history['timeline'],
        'interventions': interventions
    })

@teacher_bp.route('/api/teacher/<int:tid>/stats', methods=['GET'])
@login_required
@role_required(['teacher', 'admin'])
def teacher_stats(tid):
    """Aggregate statistics for a teacher's assigned cohort."""
    current_uid = session.get('user_id')
    current_role = session.get('role')
    if current_role == 'teacher' and current_uid != tid:
        return jsonify({'error': 'Forbidden'}), 403

    db = get_db()
    if current_role == 'admin':
        students = db.execute("SELECT id as sid FROM students").fetchall()
    else:
        students = db.execute("SELECT id as sid FROM students WHERE teacher_id=?", (tid,)).fetchall()

    counts = {
        'total': len(students),
        'Low': 0, 'Medium': 0, 'High': 0,
        'worsening': 0,
        'improving': 0,
        'active_interventions': 0
    }

    for stu in students:
        history = get_student_academic_history(stu['sid'], db)
        cat = history['current_risk_category']
        trend = history['trend_status']
        if cat in counts:
            counts[cat] += 1
        if trend == 'Worsening':
            counts['worsening'] += 1
        elif trend == 'Improving':
            counts['improving'] += 1

    # Active interventions scoped to teacher (or campus-wide for admin)
    if current_role == 'admin':
        active_int_count = db.execute("""
            SELECT COUNT(*) as c FROM interventions
            WHERE status IN ('Pending', 'In Progress')
        """).fetchone()['c']
    else:
        active_int_count = db.execute("""
            SELECT COUNT(*) as c FROM interventions
            WHERE status IN ('Pending', 'In Progress') AND teacher_id = ?
        """, (tid,)).fetchone()['c']
    counts['active_interventions'] = active_int_count

    db.close()
    return jsonify(counts)

@teacher_bp.route('/api/teacher/interventions', methods=['POST'])
@login_required
@role_required(['teacher', 'admin'])
def create_intervention():
    """Create and record an intervention for an at-risk student."""
    data = request.get_json(silent=True) or {}
    is_valid, errors = validate_intervention_payload(data)
    if not is_valid:
        return jsonify({'error': 'Validation failed', 'details': errors}), 400

    student_id = data.get('student_id')
    if not student_id:
        return jsonify({'error': 'student_id is required'}), 400

    teacher_id = session.get('user_id')
    current_role = session.get('role')
    db = get_db()

    # Verify student exists and capture current risk score before intervention
    stu = db.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    if not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    # IDOR protection: Teachers can only intervene for their assigned students
    if current_role == 'teacher' and stu['teacher_id'] != teacher_id:
        db.close()
        return jsonify({'error': 'Forbidden: You can only record interventions for your assigned students.'}), 403

    history = get_student_academic_history(stu['id'], db)
    current_risk = history['current_risk_score']

    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO interventions (
            student_id, teacher_id, type, reason, notes, status, risk_score_before, risk_score_after
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        stu['id'],
        teacher_id,
        data['type'],
        data['reason'],
        data.get('notes', ''),
        data.get('status', 'Pending'),
        current_risk,
        None
    ))
    new_id = cursor.lastrowid
    
    # Auto-notify student about new intervention plan
    add_notification(
        db,
        stu['user_id'],
        f"🎯 New Mentorship Plan: {data['type']}",
        f"{session.get('name')} has initiated an academic intervention ({data['type']}) for you. Reason: {data['reason']}",
        'info'
    )
    db.commit()

    log_audit(db, teacher_id, session.get('name'), 'CREATE_INTERVENTION',
              'intervention', new_id, f"Created {data['type']} for student {stu['roll_no']}")
    db.close()

    return jsonify({
        'message': 'Intervention recorded successfully',
        'intervention_id': new_id,
        'baseline_risk': current_risk
    }), 201

@teacher_bp.route('/api/teacher/interventions/<int:iid>', methods=['PUT'])
@login_required
@role_required(['teacher', 'admin'])
def update_intervention(iid):
    """Update status, notes, or outcome of an existing intervention."""
    data = request.get_json(silent=True) or {}
    db = get_db()
    existing = db.execute("SELECT * FROM interventions WHERE id=?", (iid,)).fetchone()
    if not existing:
        db.close()
        return jsonify({'error': 'Intervention not found'}), 404

    current_uid = session.get('user_id')
    current_role = session.get('role')

    # IDOR protection: Teachers can only update their own interventions
    if current_role == 'teacher' and existing['teacher_id'] != current_uid:
        db.close()
        return jsonify({'error': 'Forbidden: You can only update your own interventions.'}), 403

    new_status = data.get('status', existing['status'])
    new_notes  = data.get('notes', existing['notes'])

    # If completing intervention, compute current risk score as risk_score_after
    score_after = existing['risk_score_after']
    if new_status == 'Completed' and score_after is None:
        history = get_student_academic_history(existing['student_id'], db)
        score_after = history['current_risk_score']

    db.execute("""
        UPDATE interventions
        SET status = ?, notes = ?, risk_score_after = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
    """, (new_status, new_notes, score_after, iid))
    db.commit()

    log_audit(db, session.get('user_id'), session.get('name'), 'UPDATE_INTERVENTION',
              'intervention', iid, f"Updated status to {new_status}")
    db.close()

    return jsonify({'message': 'Intervention updated successfully', 'risk_score_after': score_after})

@teacher_bp.route('/api/teacher/<int:tid>/export-csv', methods=['GET'])
@login_required
@role_required(['teacher', 'admin'])
def export_cohort_csv(tid):
    """Export the teacher's student cohort to a downloadable CSV format."""
    current_uid = session.get('user_id')
    current_role = session.get('role')
    if current_role == 'teacher' and current_uid != tid:
        return jsonify({'error': 'Forbidden: You can only export your own student roster.'}), 403

    db = get_db()
    if current_role == 'admin':
        students_query = """
            SELECT u.id, u.name, u.username, u.email, u.mobile, s.roll_no, s.department, s.semester, s.id as sid
            FROM students s
            JOIN users u ON s.user_id = u.id
        """
        students = db.execute(students_query).fetchall()
    else:
        students_query = """
            SELECT u.id, u.name, u.username, u.email, u.mobile, s.roll_no, s.department, s.semester, s.id as sid
            FROM students s
            JOIN users u ON s.user_id = u.id
            WHERE s.teacher_id = ?
        """
        students = db.execute(students_query, (tid,)).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        'Student Name', 'Roll Number', 'Department', 'Semester',
        'Email', 'Mobile', 'Risk Score (0-100)', 'Risk Category',
        'Academic Trajectory', 'Current Attendance (%)', 'Internal Assessment',
        'Quiz Score', 'Missed Assignments', 'Primary Risk Driver'
    ])

    for stu in students:
        history = get_student_academic_history(stu['sid'], db)
        latest = history['latest_record'] if history['records'] else None
        top_driver = history['reasons'][0] if history['reasons'] else 'On Track'

        writer.writerow([
            stu['name'],
            stu['roll_no'],
            stu['department'],
            stu['semester'],
            stu['email'] or '',
            stu['mobile'] or '',
            history['current_risk_score'],
            history['current_risk_category'],
            history['trend_status'],
            latest['attendance_pct'] if latest else 'N/A',
            latest['internal_marks'] if latest else 'N/A',
            latest['quiz_score'] if latest else 'N/A',
            latest['assignment_missed'] if latest else 0,
            top_driver
        ])

    db.close()
    csv_data = output.getvalue()
    filename = f"student_plus_cohort_{datetime.now().strftime('%Y%m%d')}.csv"

    return Response(
        csv_data,
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={filename}'}
    )

@teacher_bp.route('/api/teacher/student/<int:uid>/parent-alert', methods=['POST'])
@login_required
@role_required(['teacher', 'admin'])
def send_parent_alert(uid):
    """
    Simulate and record sending an automated parent/guardian alert via WhatsApp or SMS.
    Logs intervention baseline, audit trail, and user notifications.
    """
    data = request.get_json(silent=True) or {}
    channel = data.get('channel', 'whatsapp').lower()
    if channel not in ['whatsapp', 'sms']:
        channel = 'whatsapp'

    db = get_db()
    stu = db.execute("SELECT s.*, u.name, u.mobile, u.email FROM students s JOIN users u ON s.user_id=u.id WHERE s.user_id=?", (uid,)).fetchone()
    if not stu:
        db.close()
        return jsonify({'error': 'Student not found'}), 404

    teacher_id = session.get('user_id')
    current_role = session.get('role')
    if current_role == 'teacher' and stu['teacher_id'] != teacher_id:
        db.close()
        return jsonify({'error': 'Forbidden: You can only alert parents of your assigned students.'}), 403

    history = get_student_academic_history(stu['id'], db)
    current_risk = history['current_risk_score']
    risk_cat = history['current_risk_category']
    latest = history['latest_record']
    att = latest['attendance_pct'] if latest else 75.0

    # Build standardized professional notification copy
    custom_note = str(data.get('custom_note', '')).strip()
    msg_body = (
        f"Respected Parent/Guardian, this is an official academic alert from StudentPlus. "
        f"Your ward {stu['name']} ({stu['roll_no']}) currently has {att:.1f}% lecture attendance "
        f"and is in the {risk_cat} Risk category (Risk Score: {current_risk}/100). "
        f"Assigned Mentor: {session.get('name')}. "
    )
    if custom_note:
        msg_body += f"Mentor Note: {custom_note}"

    # Auto-record as completed intervention
    cursor = db.cursor()
    cursor.execute("""
        INSERT INTO interventions (
            student_id, teacher_id, type, reason, notes, status, risk_score_before, risk_score_after
        ) VALUES (?, ?, 'Parent/Guardian Contact', ?, ?, 'Completed', ?, ?)
    """, (
        stu['id'],
        teacher_id,
        f"Automated {channel.upper()} early academic alert dispatched to parent/guardian",
        msg_body,
        current_risk,
        current_risk
    ))
    new_iid = cursor.lastrowid

    # Create notifications for student and teacher
    add_notification(
        db,
        stu['user_id'],
        f"📱 Parent Academic Alert Sent ({channel.upper()})",
        f"An official academic standing alert has been dispatched to your registered parent contact via {channel.upper()}.",
        'warning' if current_risk >= 65 else 'info'
    )
    add_notification(
        db,
        teacher_id,
        f"✅ Parent Alert Dispatched",
        f"Successfully delivered {channel.upper()} academic alert for {stu['name']} ({stu['roll_no']}).",
        'info'
    )

    log_audit(db, teacher_id, session.get('name'), 'PARENT_ALERT_SENT',
              'intervention', new_iid, f"Dispatched {channel.upper()} alert to parent of {stu['roll_no']}")
    db.commit()
    db.close()

    recipient_ph = stu['mobile'] or '+919876543200'
    return jsonify({
        'success': True,
        'channel': channel,
        'recipient': recipient_ph,
        'student_name': stu['name'],
        'roll_no': stu['roll_no'],
        'risk_score': current_risk,
        'message_content': msg_body,
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'intervention_id': new_iid
    })

@teacher_bp.route('/api/teacher/<int:tid>/upload-csv', methods=['POST'])
@login_required
@role_required(['teacher', 'admin'])
def upload_academic_records(tid):
    """
    Bulk ingest weekly student academic records from CSV format.
    Automatically recalculates risk and alerts teacher if high risk.
    """
    current_uid = session.get('user_id')
    current_role = session.get('role')
    if current_role == 'teacher' and current_uid != tid:
        return jsonify({'error': 'Forbidden: You can only upload records for your cohort.'}), 403

    if 'file' not in request.files:
        return jsonify({'error': 'CSV file missing in request'}), 400

    file = request.files['file']
    if not file or not file.filename.endswith('.csv'):
        return jsonify({'error': 'Only valid .csv files are supported'}), 400

    try:
        content = file.stream.read().decode('utf-8-sig')
        stream = io.StringIO(content)
        reader = csv.DictReader(stream)
    except Exception as e:
        return jsonify({'error': f'Failed to parse CSV file: {str(e)}'}), 400

    db = get_db()
    processed_count = 0
    errors = []

    for row_idx, row in enumerate(reader, 1):
        roll_no = str(row.get('roll_no', '')).strip()
        if not roll_no:
            continue

        stu = db.execute("SELECT s.id, s.user_id, s.teacher_id, u.name FROM students s JOIN users u ON s.user_id=u.id WHERE s.roll_no=?", (roll_no,)).fetchone()
        if not stu:
            errors.append(f"Row {row_idx}: Roll no '{roll_no}' not found in system")
            continue

        try:
            week = int(row.get('week', 9))
            att = float(row.get('attendance_pct', 75.0))
            att_trend = float(row.get('attendance_trend', 0.0))
            missed = int(row.get('assignment_missed', 0))
            delay = float(row.get('assignment_delay_days', 0.0))
            internal = float(row.get('internal_marks', 60.0))
            quiz = float(row.get('quiz_score', 60.0))
            logins = int(row.get('lms_logins', 10))
            drop = float(row.get('activity_drop', 0.05))

            db.execute("""
                INSERT INTO academic_records (
                    student_id, week, attendance_pct, assignment_missed,
                    assignment_delay_days, internal_marks, quiz_score,
                    lms_logins, activity_drop
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (stu['id'], week, att, missed, delay, internal, quiz, logins, drop))
            processed_count += 1

            # Check if this update pushed student to high risk
            history = get_student_academic_history(stu['id'], db)
            if history['current_risk_category'] == 'High':
                add_notification(
                    db,
                    stu['teacher_id'],
                    f"🚨 High Risk Alert: {stu['name']}",
                    f"{stu['name']} ({roll_no}) Week {week} telemetry indicates High Academic Risk ({history['current_risk_score']}/100).",
                    'warning'
                )
        except Exception as ex:
            errors.append(f"Row {row_idx}: Data conversion error: {str(ex)}")

    db.commit()
    log_audit(db, current_uid, session.get('name'), 'BULK_CSV_UPLOAD',
              'academic_records', processed_count, f"Uploaded {processed_count} weekly academic records")
    db.close()

    return jsonify({
        'success': True,
        'records_processed': processed_count,
        'errors': errors
    })
