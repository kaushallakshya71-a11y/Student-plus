"""
Notifications Blueprint for StudentPlus.
Handles user in-app notifications, unread counts, marking as read,
and automated alert triggers for high-risk detection and interventions.
"""
import os
import sys
from flask import Blueprint, jsonify, session, request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from database.db import get_db
from utils.security import login_required

notifications_bp = Blueprint('notifications', __name__)

def add_notification(db, user_id, title, message, notif_type='info'):
    """Helper to record an in-app notification for any user."""
    try:
        db.execute("""
            INSERT INTO notifications (user_id, title, message, type, is_read)
            VALUES (?, ?, ?, ?, 0)
        """, (user_id, title, message, notif_type))
        db.commit()
        return True
    except Exception as e:
        print(f"[NOTIFICATION ERROR] Failed to create notification for user {user_id}: {e}")
        return False

@notifications_bp.route('/api/notifications', methods=['GET'])
@login_required
def get_user_notifications():
    """Retrieve all notifications and unread badge count for the logged-in user."""
    user_id = session.get('user_id')
    db = get_db()
    
    rows = db.execute("""
        SELECT id, user_id, title, message, type, is_read, created_at
        FROM notifications
        WHERE user_id = ?
        ORDER BY created_at DESC
        LIMIT 40
    """, (user_id,)).fetchall()
    
    unread_count = db.execute("""
        SELECT COUNT(*) as c FROM notifications
        WHERE user_id = ? AND is_read = 0
    """, (user_id,)).fetchone()['c']
    
    db.close()
    
    items = [dict(r) for r in rows]
    return jsonify({
        'notifications': items,
        'unread_count': unread_count
    })

@notifications_bp.route('/api/notifications/<int:nid>/read', methods=['POST'])
@login_required
def mark_notification_read(nid):
    """Mark a specific notification as read with ownership verification."""
    user_id = session.get('user_id')
    db = get_db()
    
    notif = db.execute("SELECT user_id FROM notifications WHERE id=?", (nid,)).fetchone()
    if not notif:
        db.close()
        return jsonify({'error': 'Notification not found'}), 404
        
    if notif['user_id'] != user_id:
        db.close()
        return jsonify({'error': 'Forbidden: You cannot modify another user\'s notification.'}), 403
        
    db.execute("UPDATE notifications SET is_read = 1 WHERE id = ?", (nid,))
    db.commit()
    db.close()
    
    return jsonify({'success': True, 'id': nid})

@notifications_bp.route('/api/notifications/read-all', methods=['POST'])
@login_required
def mark_all_notifications_read():
    """Mark all notifications as read for current user."""
    user_id = session.get('user_id')
    db = get_db()
    
    db.execute("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))
    db.commit()
    db.close()
    
    return jsonify({'success': True, 'message': 'All notifications marked as read'})
