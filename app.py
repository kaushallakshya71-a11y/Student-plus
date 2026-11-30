"""
StudentPlus — Early Academic Warning System.
Configured with dual-stack localhost binding (IPv4 + IPv6), session security,
server-side route guards, anti-cache headers, and easy login/logout flows.
"""
import os, sys
from datetime import timedelta
sys.path.insert(0, os.path.dirname(__file__))

from flask import Flask, send_from_directory, session, redirect, jsonify, request
from flask_cors import CORS
from database.db import init_db
from routes.auth          import auth_bp
from routes.student       import student_bp
from routes.teacher       import teacher_bp
from routes.admin         import admin_bp
from routes.notifications import notifications_bp

app = Flask(__name__, static_folder='frontend', static_url_path='')

# Configuration & Security
app.secret_key = os.environ.get('SECRET_KEY', 'student-pluse-dev-secret-key-2026')
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
)

CORS(app, supports_credentials=True)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(student_bp)
app.register_blueprint(teacher_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(notifications_bp)

# Anti-cache & Security headers on all responses
@app.after_request
def add_security_and_cache_headers(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'SAMEORIGIN'
    return response

# Global API Error Handlers
@app.errorhandler(400)
def bad_request(e):
    return jsonify({'error': 'Bad request or invalid parameters'}), 400

@app.errorhandler(401)
def unauthorized(e):
    return jsonify({'error': 'Unauthorized: Please log in to proceed'}), 401

@app.errorhandler(403)
def forbidden(e):
    return jsonify({'error': 'Forbidden: Insufficient permissions'}), 403

@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Requested API endpoint not found'}), 404
    return send_from_directory('frontend', 'index.html')

@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'An internal server error occurred. Please contact support.'}), 500

# Server-Side Page Routes
@app.route('/')
def index():
    # If explicitly switching account or clearing, stay on login page
    if request.args.get('switch') or request.args.get('logout') or request.args.get('login'):
        session.clear()
        return send_from_directory('frontend', 'index.html')

    # If already logged in, redirect to dashboard
    role = session.get('role')
    if role == 'student':
        return redirect('/student')
    elif role == 'teacher':
        return redirect('/teacher')
    elif role == 'admin':
        return redirect('/admin')

    return send_from_directory('frontend', 'index.html')

@app.route('/login')
def login_page():
    # Always allow access to login page
    return send_from_directory('frontend', 'index.html')

@app.route('/logout')
def logout_page():
    session.clear()
    return redirect('/')

@app.route('/student')
def student_page():
    if session.get('role') != 'student':
        return redirect('/')
    return send_from_directory('frontend', 'student.html')

@app.route('/teacher')
def teacher_page():
    if session.get('role') != 'teacher':
        return redirect('/')
    return send_from_directory('frontend', 'teacher.html')

@app.route('/admin')
def admin_page():
    if session.get('role') != 'admin':
        return redirect('/')
    return send_from_directory('frontend', 'admin.html')

# Health check
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'healthy',
        'service': 'StudentPlus',
        'tagline': 'Early Academic Warning System',
        'version': '2.0.0'
    })

# Initialize DB on startup
init_db()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    print("\n🎓 ========================================================")
    print("   STUDENTPLUS — Early Academic Warning System (v2.0)")
    print("   ========================================================")
    print(f"   🌐 Localhost URL : http://localhost:{port}")
    print(f"   🌐 IPv4 Direct   : http://127.0.0.1:{port}")
    print("   --------------------------------------------------------")
    print("   Demo Accounts:")
    print("     Admin   : admin.eaws@gmail.com   | +919876543210 | admin123")
    print("     Teacher : dr.sharma@gmail.com    | +919876543211 | teach123")
    print("     Student : aarav.singh@gmail.com  | +919876543213 | stu123")
    print("     Student : sneha.nair@gmail.com   | +919876543216 | stu123 (High Risk)")
    print("   ========================================================\n")

    # Bind to '::' with dual-stack fallback to '0.0.0.0'
    # This guarantees that http://localhost:5001 works on macOS whether IPv6 (::1) or IPv4 (127.0.0.1) is queried!
    try:
        app.run(host='::', port=port, debug=False)
    except Exception:
        app.run(host='0.0.0.0', port=port, debug=False)
