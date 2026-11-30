"""
Input validation utilities for EAWS API requests.
Validates ranges, data types, Gmail format, Indian mobile numbers, and password policy.
"""
import re

GMAIL_REGEX = re.compile(r'^[a-zA-Z0-9._%+-]+@gmail\.com$', re.IGNORECASE)
INDIAN_MOBILE_CLEAN_REGEX = re.compile(r'^[6-9]\d{9}$')

def validate_gmail(email: str):
    """
    Validates that an email is a valid Gmail address.
    Returns (is_valid, normalized_email, error_message).
    """
    if not email or not isinstance(email, str):
        return False, None, "Email address is required"
    
    email = email.strip().lower()
    if '@' not in email:
        return False, None, "Invalid email format"
    
    domain = email.split('@')[-1]
    if domain != 'gmail.com':
        return False, None, "Only valid @gmail.com email addresses are accepted"
    
    if not GMAIL_REGEX.match(email):
        return False, None, "Invalid Gmail address format"
    
    return True, email, None

def validate_indian_mobile(mobile: str):
    """
    Validates and normalizes Indian mobile numbers.
    Accepted formats:
      +91 9876543210, +91-9876543210, +919876543210, 09876543210, 9876543210
    Returns:
      (is_valid: bool, normalized: str, error_message: str)
      Normalized format: '+919876543210'
    """
    if not mobile or not isinstance(mobile, str):
        return False, None, "Mobile number is required"
    
    # Strip spaces, hyphens, brackets
    cleaned = re.sub(r'[\s\-\(\)\.]', '', mobile.strip())
    
    # Remove leading +91 or 91 or 0
    if cleaned.startswith('+91'):
        raw_10 = cleaned[3:]
    elif cleaned.startswith('91') and len(cleaned) == 12:
        raw_10 = cleaned[2:]
    elif cleaned.startswith('0') and len(cleaned) == 11:
        raw_10 = cleaned[1:]
    else:
        raw_10 = cleaned

    if not INDIAN_MOBILE_CLEAN_REGEX.match(raw_10):
        return False, None, "Invalid Indian mobile number. Must be 10 digits starting with 6, 7, 8, or 9 (e.g. +91 9876543210)."

    return True, f"+91{raw_10}", None

def validate_login_identifier(identifier: str):
    """
    Identifies whether the login input is a Gmail address, Indian mobile number, or username fallback.
    Returns:
      (id_type: 'email'|'mobile'|'username', normalized_value: str, error_message: str)
    """
    if not identifier or not isinstance(identifier, str):
        return None, None, "Login identifier is required"
    
    identifier = identifier.strip()
    
    # Check if input is an email
    if '@' in identifier:
        is_valid, norm_email, err = validate_gmail(identifier)
        if is_valid:
            return 'email', norm_email, None
        return None, None, err

    # Check if input looks like a phone number (contains + or starts with digit)
    cleaned_digits = re.sub(r'[\s\-\(\)\.+]', '', identifier)
    if cleaned_digits.isdigit() and len(cleaned_digits) >= 10:
        is_valid, norm_phone, err = validate_indian_mobile(identifier)
        if is_valid:
            return 'mobile', norm_phone, None
        return None, None, err

    # Fallback to username for backward compatibility and institutional IDs
    if re.match(r'^[a-zA-Z0-9_.-]{3,50}$', identifier):
        return 'username', identifier, None

    return None, None, "Please enter a valid Gmail (@gmail.com) or Indian mobile number (+91)."

def check_password_strength(password: str) -> dict:
    """
    Evaluates password strength and returns breakdown of requirements.
    Rules:
      1. Min 8 characters
      2. At least 1 uppercase letter
      3. At least 1 lowercase letter
      4. At least 1 numeric digit
      5. At least 1 special character
    """
    pwd = str(password or '')
    checks = {
        'min_length': len(pwd) >= 8,
        'has_upper': bool(re.search(r'[A-Z]', pwd)),
        'has_lower': bool(re.search(r'[a-z]', pwd)),
        'has_digit': bool(re.search(r'\d', pwd)),
        'has_special': bool(re.search(r'[!@#$%^&*(),.?":{}|<>_\-+=\[\]\\/`~]', pwd)),
    }
    
    passed_count = sum(1 for v in checks.values() if v)
    if len(pwd) == 0:
        strength = 'None'
        score = 0
    elif passed_count <= 2 or len(pwd) < 6:
        strength = 'Weak'
        score = 1
    elif passed_count < 5 or len(pwd) < 8:
        strength = 'Medium'
        score = 2
    else:
        strength = 'Strong'
        score = 3

    errors = []
    if not checks['min_length']:
        errors.append("At least 8 characters")
    if not checks['has_upper']:
        errors.append("At least one uppercase letter (A-Z)")
    if not checks['has_lower']:
        errors.append("At least one lowercase letter (a-z)")
    if not checks['has_digit']:
        errors.append("At least one number (0-9)")
    if not checks['has_special']:
        errors.append("At least one special character (!@#$%^&*)")

    return {
        'score': score,
        'strength': strength,
        'checks': checks,
        'errors': errors,
        'is_strong': passed_count == 5
    }

def validate_password_policy(password: str, strict: bool = False):
    """
    Validates password against security policy.
    If strict is True, all 5 criteria must pass.
    Otherwise, length >= 6 is required (for backwards compatibility).
    """
    if not password or not isinstance(password, str):
        return False, ["Password is required"]
    
    pwd = password.strip()
    if strict:
        res = check_password_strength(pwd)
        if not res['is_strong']:
            return False, res['errors']
        return True, []
    else:
        if len(pwd) < 6:
            return False, ["Password must be at least 6 characters long"]
        return True, []

def validate_user_payload(data: dict, is_update: bool = False):
    """Validate user creation / update payload."""
    errors = []
    if not isinstance(data, dict):
        return False, ["Invalid payload format; expected JSON object"]

    if not is_update:
        name = str(data.get('name', '')).strip()
        username = str(data.get('username', '')).strip()
        password = str(data.get('password', '')).strip()
        role = str(data.get('role', '')).strip()

        if not name or len(name) < 2 or len(name) > 100:
            errors.append("Name must be between 2 and 100 characters")
        if not username or len(username) < 3 or len(username) > 50:
            errors.append("Username must be between 3 and 50 alphanumeric characters")
        if not password or len(password) < 6:
            errors.append("Password must be at least 6 characters long")
        if role not in ('student', 'teacher', 'admin'):
            errors.append("Role must be one of 'student', 'teacher', 'admin'")
        
        # Optional email & mobile
        if 'email' in data and data['email']:
            ok, _, err = validate_gmail(data['email'])
            if not ok:
                errors.append(err)
        if 'mobile' in data and data['mobile']:
            ok, _, err = validate_indian_mobile(data['mobile'])
            if not ok:
                errors.append(err)
    else:
        if 'name' in data:
            name = str(data['name']).strip()
            if not name or len(name) < 2 or len(name) > 100:
                errors.append("Name must be between 2 and 100 characters")
        if 'role' in data and data['role'] not in ('student', 'teacher', 'admin'):
            errors.append("Role must be one of 'student', 'teacher', 'admin'")
        if 'password' in data and data['password']:
            pwd = str(data['password']).strip()
            if len(pwd) < 6:
                errors.append("Password must be at least 6 characters long")
        if 'email' in data and data['email']:
            ok, _, err = validate_gmail(data['email'])
            if not ok:
                errors.append(err)
        if 'mobile' in data and data['mobile']:
            ok, _, err = validate_indian_mobile(data['mobile'])
            if not ok:
                errors.append(err)

    return (len(errors) == 0), errors

def validate_intervention_payload(data: dict):
    """Validate intervention creation/update payload."""
    errors = []
    if not isinstance(data, dict):
        return False, ["Invalid payload format; expected JSON object"]

    valid_types = {
        'Counselling',
        'Attendance Follow-up',
        'Parent/Guardian Contact',
        'Extra Assignment',
        'Academic Support',
        'Mentor Meeting'
    }
    valid_statuses = {'Pending', 'In Progress', 'Completed'}

    itype = str(data.get('type', '')).strip()
    reason = str(data.get('reason', '')).strip()
    status = str(data.get('status', 'Pending')).strip()

    if itype not in valid_types:
        errors.append(f"Intervention type must be one of {list(valid_types)}")
    if not reason or len(reason) < 5 or len(reason) > 500:
        errors.append("Reason must be between 5 and 500 characters")
    if status not in valid_statuses:
        errors.append(f"Status must be one of {list(valid_statuses)}")

    return (len(errors) == 0), errors

def validate_simulation_payload(data: dict):
    """Validate What-If scenario inputs."""
    errors = []
    if not isinstance(data, dict):
        return False, ["Invalid payload format; expected JSON object"]

    numeric_ranges = {
        'attendance_pct': (0, 100, "Attendance percentage must be between 0 and 100"),
        'internal_marks': (0, 100, "Internal marks must be between 0 and 100"),
        'quiz_score': (0, 100, "Quiz score must be between 0 and 100"),
        'assignment_missed': (0, 30, "Assignment missed must be between 0 and 30"),
        'assignment_delay_days': (0, 60, "Assignment delay must be between 0 and 60 days"),
        'lms_logins': (0, 100, "LMS logins must be between 0 and 100"),
    }

    for key, (min_val, max_val, msg) in numeric_ranges.items():
        if key in data and data[key] is not None:
            try:
                val = float(data[key])
                if val < min_val or val > max_val:
                    errors.append(msg)
            except (ValueError, TypeError):
                errors.append(f"Invalid numeric value for {key}")

    return (len(errors) == 0), errors
