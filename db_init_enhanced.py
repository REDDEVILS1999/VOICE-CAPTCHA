import sqlite3
import threading
import bcrypt
import os
from datetime import datetime, timedelta

# Use fixed path that works from both Windows and WSL
# Database is located in D:\VOICE CAPTCHA\config.db
DB_PATH = os.path.join(os.path.dirname(__file__), "app", "services", "voicecaptcha.db")
# Temporarily disable threading lock to debug hanging issue
# db_lock = threading.Lock()

def init_db():
    """Initialize database with enhanced user management"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Keep existing captcha_config table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS captcha_config (
                id INTEGER PRIMARY KEY,
                captcha_length INTEGER,
                retry_attempts INTEGER,
                prompt_wav_path TEXT
            )
        """)

        # Add new user management tables
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT DEFAULT 'user',
                is_active BOOLEAN DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token TEXT UNIQUE NOT NULL,
                refresh_token TEXT UNIQUE,
                expires_at TIMESTAMP NOT NULL,
                refresh_expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                action TEXT NOT NULL,
                resource TEXT,
                details TEXT,
                ip_address TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        """)

        # Insert default captcha config if not exists
        cursor.execute("SELECT COUNT(*) FROM captcha_config")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO captcha_config (id, captcha_length, retry_attempts, prompt_wav_path)
                VALUES (1, 5, 3, '/usr/share/asterisk/sounds/en/hello-world.wav')
            """)
            print("Default captcha config inserted.")

        # Create default admin user if not exists
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
        if cursor.fetchone()[0] == 0:
            # Hash default password
            default_password = "admin123"
            salt = bcrypt.gensalt()
            password_hash = bcrypt.hashpw(default_password.encode('utf-8'), salt)

            cursor.execute("""
                INSERT INTO users (username, email, password_hash, role)
                VALUES (?, ?, ?, ?)
            """, ("admin", "admin@voicecaptcha.local", password_hash.decode('utf-8'), "admin"))
            print("Default admin user created: admin/admin123")

        conn.commit()
        print("Enhanced database initialization complete.")
    finally:
        conn.close()

def create_user(username, email, password, role="user"):
    """Create a new user with hashed password"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Hash password
        salt = bcrypt.gensalt()
        password_hash = bcrypt.hashpw(password.encode('utf-8'), salt)

        cursor.execute("""
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
        """, (username, email, password_hash.decode('utf-8'), role))

        user_id = cursor.lastrowid
        conn.commit()
        return user_id
    except sqlite3.IntegrityError as e:
        raise ValueError(f"User creation failed: {str(e)}")
    finally:
        conn.close()

def authenticate_user(username, password):
    """Authenticate user and return user data if valid"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT id, username, email, password_hash, role, is_active
            FROM users
            WHERE username = ? AND is_active = 1
        """, (username,))

        user = cursor.fetchone()

        if user and bcrypt.checkpw(password.encode('utf-8'), user[3].encode('utf-8')):
            return {
                'id': user[0],
                'username': user[1],
                'email': user[2],
                'role': user[4],
                'is_active': bool(user[5])
            }
        return None
    finally:
        conn.close()

def create_session(user_id, token, refresh_token=None):
    """Create a new user session"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        # Set expiration times
        expires_at = datetime.utcnow() + timedelta(minutes=15)  # Access token: 15 min
        refresh_expires_at = datetime.utcnow() + timedelta(days=7) if refresh_token else None  # Refresh token: 7 days

        cursor.execute("""
            INSERT INTO user_sessions (user_id, token, refresh_token, expires_at, refresh_expires_at)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, token, refresh_token, expires_at, refresh_expires_at))

        session_id = cursor.lastrowid
        conn.commit()
        return session_id
    finally:
        conn.close()

def validate_session(token):
    """Validate if session token is active and not expired"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT user_id, expires_at
            FROM user_sessions
            WHERE token = ? AND expires_at > datetime('now')
        """, (token,))

        session = cursor.fetchone()

        return session[0] if session else None
    finally:
        conn.close()

def refresh_user_token(refresh_token):
    """Validate refresh token and return new access token"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT user_id
            FROM user_sessions
            WHERE refresh_token = ? AND refresh_expires_at > datetime('now')
        """, (refresh_token,))

        session = cursor.fetchone()

        if session:
            # Get user details
            cursor.execute("SELECT username, role FROM users WHERE id = ?", (session[0],))
            user = cursor.fetchone()

            if user:
                # Generate new tokens (this will be handled by JWT service)
                return {
                    'user_id': session[0],
                    'username': user[0],
                    'role': user[1]
                }

        return None
    finally:
        conn.close()

def log_audit(user_id, action, resource=None, details=None, ip_address=None):
    """Log user actions for audit purposes"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO audit_log (user_id, action, resource, details, ip_address)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, action, resource, details, ip_address))

        conn.commit()
    finally:
        conn.close()

def cleanup_expired_sessions():
    """Clean up expired sessions (run periodically)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("DELETE FROM user_sessions WHERE expires_at < datetime('now')")
        deleted_count = cursor.rowcount

        conn.commit()

        if deleted_count > 0:
            print(f"Cleaned up {deleted_count} expired sessions")
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully!")
