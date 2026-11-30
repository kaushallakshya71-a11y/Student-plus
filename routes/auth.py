"""
Auth routes — login / logout / session check / password strength / forgot password / profile.
Hardened with bcrypt verification, Gmail & Indian mobile login, active status checking, and audit logging.
"""
import sys, os
from flask import Blueprint, request, jsonify, session

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from database.db import get_db
from utils.security import (
    verify_password, hash_password, login_required,
    check_login_rate_limit, record_failed_login, clear_login_attempts
)
from utils.audit import log_audit
from utils.validators import (
    validate_login_identifier,
    validate_gmail,
    validate_indian_mobile,
    check_password_strength,
    validate_password_policy
)

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/api/login', methods=['POST'])
def login():
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        return jsonify({'error': 'Invalid request payload'}), 400

    # Support either 'identifier' (modern UI) or 'username' (legacy/API)
    raw_identifier = data.get('identifier') or data.get('username') or ''
    raw_identifier = str(raw_identifier).strip()
    password = str(data.get('password', '')).strip()

    if not raw_identifier or not password:
        return jsonify({'error': 'Login identifier (Gmail / Mobile / Username) and password are required'}), 400

    # Classify identifier
    id_type, normalized_val, val_err = validate_login_identifier(raw_identifier)
    if val_err:
        return jsonify({'error': val_err}), 400

    # Brute-force rate limiting check
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1')
    rate_key = f"{client_ip}:{normalized_val.lower()}"
    allowed, retry_sec = check_login_rate_limit(rate_key, max_attempts=8, window_seconds=60)
    if not allowed:
        return jsonify({'error': f'Too many failed login attempts. Please wait {retry_sec} seconds before trying again.'}), 429

    db = get_db()

    # Query based on identifier type
    if id_type == 'email':
        user = db.execute("SELECT * FROM users WHERE LOWER(email) = LOWER(?)", (normalized_val,)).fetchone()
    elif id_type == 'mobile':
        user = db.execute("SELECT * FROM users WHERE mobile = ?", (normalized_val,)).fetchone()
    else:
        # Username fallback — also check email/mobile just in case
        user = db.execute("""
            SELECT * FROM users 
            WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?) OR mobile = ?
        """, (normalized_val, normalized_val, normalized_val)).fetchone()

    if not user:
        record_failed_login(rate_key)
        db.close()
        return jsonify({'error': 'Invalid credentials. Please check your Gmail, Mobile number, or Username.'}), 401

    # Check active status
    if 'is_active' in user.keys() and not user['is_active']:
        db.close()
        return jsonify({'error': 'Account is deactivated. Please contact your institutional administrator.'}), 403

    # Verify password with bcrypt / legacy fallback
    if not verify_password(password, user['password']):
        record_failed_login(rate_key)
        db.close()
        return jsonify({'error': 'Invalid credentials. Incorrect password.'}), 401

    # Login successful: clear rate limiting tracking
    clear_login_attempts(rate_key)


    # Transparently upgrade legacy SHA-256 passwords to bcrypt
    if not user['password'].startswith(('$2a$', '$2b$', '$2y$')):
        upgraded_hash = hash_password(password)
        db.execute("UPDATE users SET password=? WHERE id=?", (upgraded_hash, user['id']))
        db.commit()

    # Set secure session
    session.clear()
    session['user_id'] = user['id']
    session['role']    = user['role']
    session['name']    = user['name']
    session.permanent  = True

    # Audit log
    log_audit(db, user['id'], user['name'], 'LOGIN', 'user', user['id'], 
              f"User {user['username']} logged in via {id_type} as {user['role']}")
    db.close()

    return jsonify({
        'message': 'Login successful',
        'role': user['role'],
        'name': user['name'],
        'id': user['id'],
        'email': user['email'] if 'email' in user.keys() else None,
        'mobile': user['mobile'] if 'mobile' in user.keys() else None
    })

@auth_bp.route('/api/logout', methods=['POST'])
def logout():
    uid = session.get('user_id')
    uname = session.get('name', 'Unknown')
    if uid:
        db = get_db()
        log_audit(db, uid, uname, 'LOGOUT', 'user', uid, "User logged out")
        db.close()

    session.clear()
    return jsonify({'message': 'Logged out successfully'})

@auth_bp.route('/api/me', methods=['GET'])
def me():
    if 'user_id' not in session:
        return jsonify({'error': 'Not authenticated'}), 401
    
    db = get_db()
    user = db.execute("SELECT id, name, username, role, email, mobile FROM users WHERE id=?", (session['user_id'],)).fetchone()
    db.close()
    
    if not user:
        session.clear()
        return jsonify({'error': 'User not found'}), 401

    return jsonify({
        'id': user['id'],
        'role': user['role'],
        'name': user['name'],
        'username': user['username'],
        'email': user['email'],
        'mobile': user['mobile']
    })

@auth_bp.route('/api/password-strength', methods=['POST'])
def password_strength():
    data = request.get_json(silent=True) or {}
    pwd = str(data.get('password', ''))
    return jsonify(check_password_strength(pwd))

@auth_bp.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json(silent=True) or {}
    identifier = str(data.get('identifier', '')).strip()

    # Provide clear, honest feedback that email service is not configured in this demo
    return jsonify({
        'status': 'info',
        'message': 'Password reset service is not configured in this demo. Please use the one-click demo login buttons or contact the institutional administrator (admin.eaws@gmail.com) for password assistance.'
    }), 200

@auth_bp.route('/api/profile', methods=['GET', 'PUT'])
@login_required
def profile():
    user_id = session['user_id']
    db = get_db()

    if request.method == 'GET':
        user = db.execute("""
            SELECT id, name, username, role, email, mobile, is_active, created_at
            FROM users WHERE id = ?
        """, (user_id,)).fetchone()

        if not user:
            db.close()
            return jsonify({'error': 'User not found'}), 404

        res = dict(user)
        # If student, attach department and roll_no
        if user['role'] == 'student':
            stu = db.execute("""
                SELECT s.roll_no, s.department, s.semester, u.name as teacher_name
                FROM students s
                LEFT JOIN users u ON s.teacher_id = u.id
                WHERE s.user_id = ?
            """, (user_id,)).fetchone()
            if stu:
                res.update(dict(stu))

        db.close()
        return jsonify(res)

    # PUT — Update profile
    data = request.get_json(silent=True)
    if not data or not isinstance(data, dict):
        db.close()
        return jsonify({'error': 'Invalid payload'}), 400

    user = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        db.close()
        return jsonify({'error': 'User not found'}), 404

    updates = []
    params = []

    # Update name
    if 'name' in data and data['name']:
        new_name = str(data['name']).strip()
        if len(new_name) < 2 or len(new_name) > 100:
            db.close()
            return jsonify({'error': 'Name must be between 2 and 100 characters'}), 400
        updates.append("name = ?")
        params.append(new_name)
        session['name'] = new_name

    # Update email (strict Gmail)
    if 'email' in data and data['email']:
        ok, norm_email, err = validate_gmail(data['email'])
        if not ok:
            db.close()
            return jsonify({'error': err}), 400
        # Check uniqueness
        dup = db.execute("SELECT id FROM users WHERE LOWER(email) = LOWER(?) AND id != ?", (norm_email, user_id)).fetchone()
        if dup:
            db.close()
            return jsonify({'error': 'This Gmail address is already registered with another account'}), 409
        updates.append("email = ?")
        params.append(norm_email)

    # Update mobile (strict Indian mobile)
    if 'mobile' in data and data['mobile']:
        ok, norm_mobile, err = validate_indian_mobile(data['mobile'])
        if not ok:
            db.close()
            return jsonify({'error': err}), 400
        dup = db.execute("SELECT id FROM users WHERE mobile = ? AND id != ?", (norm_mobile, user_id)).fetchone()
        if dup:
            db.close()
            return jsonify({'error': 'This mobile number is already registered with another account'}), 409
        updates.append("mobile = ?")
        params.append(norm_mobile)

    # Change password
    if 'new_password' in data and data['new_password']:
        curr_pwd = str(data.get('current_password', '')).strip()
        if not curr_pwd or not verify_password(curr_pwd, user['password']):
            db.close()
            return jsonify({'error': 'Current password verification failed'}), 400

        new_pwd = str(data['new_password']).strip()
        ok, pwd_errors = validate_password_policy(new_pwd, strict=True)
        if not ok:
            db.close()
            return jsonify({'error': f"Password does not meet policy: {', '.join(pwd_errors)}"}), 400

        new_hash = hash_password(new_pwd)
        updates.append("password = ?")
        params.append(new_hash)

    if updates:
        params.append(user_id)
        db.execute(f"UPDATE users SET {', '.join(updates)}, updated_at = CURRENT_TIMESTAMP WHERE id = ?", params)
        db.commit()
        log_audit(db, user_id, session['name'], 'UPDATE_PROFILE', 'user', user_id, "User updated their profile")

    # Fetch updated
    updated_user = db.execute("SELECT id, name, username, role, email, mobile FROM users WHERE id = ?", (user_id,)).fetchone()
    db.close()

    return jsonify({
        'message': 'Profile updated successfully',
        'user': dict(updated_user)
    })
