"""
Audit Logging Utility for EAWS.
Tracks security and administrative events into audit_logs table.
"""
import sqlite3

def log_audit(db: sqlite3.Connection, user_id: int, user_name: str, action: str, 
              target_type: str = None, target_id: int = None, details: str = None):
    """Insert an entry into the audit_logs table."""
    try:
        db.execute("""
            INSERT INTO audit_logs (user_id, user_name, action, target_type, target_id, details)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, user_name, action, target_type, target_id, details))
        db.commit()
    except Exception as e:
        # Audit logging failure should not crash the main operation, but print warning
        print(f"[AUDIT LOG WARNING] Failed to record audit log: {e}")
