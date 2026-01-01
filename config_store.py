import sqlite3
import os

# Use path that works in both Windows and WSL
DB_PATH = os.path.join(os.path.dirname(__file__), "app", "services", "voicecaptcha.db")

def get_config():
    """Get current voice captcha configuration"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("SELECT * FROM captcha_config WHERE id = 1")
        row = cursor.fetchone()

        if row:
            return {
                "captcha_length": row[1],
                "retry_attempts": row[2],
                "prompt_wav_path": row[3]
            }
        return None
    finally:
        conn.close()

def update_config(captcha_length=None, retry_attempts=None, prompt_wav_path=None):
    """Update voice captcha configuration"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        updates = []
        params = []

        if captcha_length is not None:
            updates.append("captcha_length = ?")
            params.append(captcha_length)

        if retry_attempts is not None:
            updates.append("retry_attempts = ?")
            params.append(retry_attempts)

        if prompt_wav_path is not None:
            updates.append("prompt_wav_path = ?")
            params.append(prompt_wav_path)

        if updates:
            query = f"UPDATE captcha_config SET {', '.join(updates)} WHERE id = 1"
            cursor.execute(query, params)
            conn.commit()
            return True

        return False
    finally:
        conn.close()

def init_default_config():
    """Initialize default configuration if not exists"""
    config = get_config()
    if not config:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO captcha_config (id, captcha_length, retry_attempts, prompt_wav_path)
                VALUES (1, 5, 3, '/usr/share/asterisk/sounds/en/hello-world.wav')
            """)

            conn.commit()
        finally:
            conn.close()

if __name__ == "__main__":
    init_default_config()
    print("Config initialized:", get_config())
