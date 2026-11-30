"""
Security and Authentication Utilities for EAWS.
Provides bcrypt password hashing, legacy migration, session decorators, and RBAC guards.
"""
import functools
import hashlib
import time
from collections import defaultdict
import bcrypt
from flask import session, jsonify, request

_LOGIN_ATTEMPTS = defaultdict(list)

def check_login_rate_limit(key: str, max_attempts: int = 8, window_seconds: int = 60) -> tuple:
    """
    Check if a key (IP or identifier) has exceeded max failed attempts in window_seconds.
    Returns (is_allowed, seconds_remaining_if_blocked).
    """
    now = time.time()
    valid_attempts = [t for t in _LOGIN_ATTEMPTS[key] if now - t < window_seconds]
    _LOGIN_ATTEMPTS[key] = valid_attempts
    if len(valid_attempts) >= max_attempts:
        retry_after = int(window_seconds - (now - valid_attempts[0])) + 1
        return False, max(1, retry_after)
    return True, 0

def record_failed_login(key: str):
    """Record a failed login attempt."""
    _LOGIN_ATTEMPTS[key].append(time.time())

def clear_login_attempts(key: str):
    """Reset failed attempts on successful login."""
    _LOGIN_ATTEMPTS.pop(key, None)


def hash_password(password: str) -> str:
    """Hash a password using bcrypt with salt."""
    if not password:
        raise ValueError("Password cannot be empty")
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """
    Verify password against bcrypt hash.
    Supports legacy SHA-256 for backward compatibility with unmigrated hashes.
    """
    if not password or not hashed:
        return False
    try:
        # Check if hash is bcrypt ($2a$, $2b$, or $2y$)
        if hashed.startswith(('$2a$', '$2b$', '$2y$')):
            return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
        
        # Fallback to legacy SHA-256 comparison
        legacy_hash = hashlib.sha256(password.encode('utf-8')).hexdigest()
        return legacy_hash == hashed
    except Exception:
        return False

def login_required(f):
    """Decorator ensuring request has an authenticated session."""
    @functools.wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required. Please log in.'}), 401
        return f(*args, **kwargs)
    return decorated_function

def role_required(allowed_roles):
    """Decorator enforcing Role-Based Access Control (RBAC)."""
    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]

    def decorator(f):
        @functools.wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                return jsonify({'error': 'Authentication required. Please log in.'}), 401
            
            user_role = session.get('role')
            if user_role not in allowed_roles:
                return jsonify({'error': f'Access forbidden: requires one of roles {allowed_roles}'}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def student_access_guard(target_uid: int) -> bool:
    """
    Ensures that if the current user is a student, they can only access their own UID.
    Teachers and Admins can access any student UID.
    Returns True if allowed, False otherwise.
    """
    current_uid = session.get('user_id')
    current_role = session.get('role')
    
    if current_role in ('admin', 'teacher'):
        return True
    
    if current_role == 'student' and current_uid == target_uid:
        return True
        
    return False
