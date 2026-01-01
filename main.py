#!/usr/bin/env python3
from fastapi import FastAPI, Response
import jwt
import os
import sqlite3
from datetime import datetime, timedelta

# Install PyJWT if needed
try:
    import jwt
except ImportError:
    print("Installing PyJWT...")
    os.system("pip3 install PyJWT")
    import jwt

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "app", "services", "voicecaptcha.db")

def get_config():
    """Get current configuration from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT captcha_length, retry_attempts, prompt_wav_path FROM captcha_config WHERE id = 1")
        row = cursor.fetchone()
        conn.close()

        if row:
            return {
                "captcha_length": row[0],
                "retry_attempts": row[1],
                "prompt_wav_path": row[2]
            }
        return {"captcha_length": 8, "retry_attempts": 10, "prompt_wav_path": "/sounds/new.wav"}
    except Exception as e:
        print(f"Database error: {e}")
        return {"captcha_length": 8, "retry_attempts": 10, "prompt_wav_path": "/sounds/new.wav"}

def update_config(captcha_length, retry_attempts, prompt_file):
    """Update configuration in database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE captcha_config SET
                captcha_length = ?,
                retry_attempts = ?,
                prompt_wav_path = ?
            WHERE id = 1
        """, (captcha_length, retry_attempts, prompt_file))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Database update error: {e}")
        return False

app = FastAPI()

# JWT Configuration
SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

@app.post("/signin")
def signin(credentials: dict):
    """Simple authentication endpoint"""
    username = credentials.get("username")
    password = credentials.get("password")

    # Simple demo authentication
    if username == "admin" and password == "admin123":
        access_token = create_access_token(data={"sub": username, "role": "admin"})
        return {"success": True, "token": access_token, "message": "Login successful"}
    else:
        return {"success": False, "message": "Invalid credentials"}

@app.get("/")
def home():
    html_content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Secure Login - Voice CAPTCHA</title>
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 0;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .container {
            max-width: 450px;
            width: 100%;
            margin: 20px;
            background: white;
            padding: 50px 40px;
            border-radius: 20px;
            box-shadow: 0 25px 50px rgba(0,0,0,0.15);
            transition: transform 0.3s ease;
            text-align: center;
        }
        .container:hover { transform: translateY(-5px); }
        .logo { font-size: 48px; margin-bottom: 10px; }
        h1 { color: #333; margin-bottom: 10px; font-size: 28px; font-weight: 700; }
        .subtitle { color: #666; margin-bottom: 40px; font-size: 16px; }
        .form-group { margin-bottom: 25px; text-align: left; }
        label { display: block; margin-bottom: 8px; font-weight: 600; color: #333; font-size: 14px; }
        input { width: 100%; padding: 15px 20px; border: 2px solid #e1e5e9; border-radius: 12px; box-sizing: border-box; font-size: 16px; transition: all 0.3s ease; background: #f8f9fa; }
        input:focus { outline: none; border-color: #667eea; box-shadow: 0 0 0 4px rgba(102, 126, 234, 0.1); background: white; }
        button { width: 100%; padding: 15px 30px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; border-radius: 12px; cursor: pointer; font-size: 18px; font-weight: 600; transition: all 0.3s ease; margin-top: 20px; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3); }
        button:hover { transform: translateY(-3px); box-shadow: 0 8px 25px rgba(102, 126, 234, 0.4); }
        button:active { transform: translateY(0); }
        button:disabled { opacity: 0.7; cursor: not-allowed; transform: none; }
        .message { margin-top: 25px; padding: 15px 20px; border-radius: 12px; font-weight: 500; text-align: center; opacity: 0; transform: translateY(20px); transition: all 0.3s ease; }
        .message.show { opacity: 1; transform: translateY(0); }
        .success { background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%); color: #155724; border: 1px solid #c3e6cb; }
        .error { background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%); color: #721c24; border: 1px solid #f5c6cb; }
        .demo-info { margin-top: 30px; padding: 15px; background: #e8f4fd; border-radius: 10px; border-left: 4px solid #667eea; }
        .demo-info h3 { margin: 0 0 8px 0; color: #333; font-size: 16px; }
        .demo-info p { margin: 0; color: #666; font-size: 14px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">🔐</div>
        <h1>Secure Login</h1>
        <p class="subtitle">Access your secure dashboard</p>

        <form id="loginForm">
            <div class="form-group">
                <label for="username">👤 Username</label>
                <input type="text" id="username" placeholder="Enter username" required>
            </div>
            <div class="form-group">
                <label for="password">🔒 Password</label>
                <input type="password" id="password" placeholder="Enter password" required>
            </div>
            <button type="submit" id="signinBtn">🚀 Sign In</button>
        </form>

        <div class="demo-info">
            <h3>Demo Credentials</h3>
            <p><strong>Username:</strong> admin<br><strong>Password:</strong> admin123</p>
        </div>

        <div id="message" class="message"></div>
    </div>

    <script>
        const loginForm = document.getElementById('loginForm');
        const signinBtn = document.getElementById('signinBtn');
        const messageDiv = document.getElementById('message');

        function showMessage(text, type) {
            messageDiv.textContent = text;
            messageDiv.className = `message ${type} show`;
            setTimeout(() => { messageDiv.className = 'message'; }, 4000);
        }

        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();

            const username = document.getElementById('username').value.trim();
            const password = document.getElementById('password').value.trim();

            if (!username || !password) {
                showMessage('Please enter both username and password', 'error');
                return;
            }

            // Show loading state
            const originalText = signinBtn.textContent;
            signinBtn.innerHTML = '<div class="loading"></div>Signing In...';
            signinBtn.disabled = true;

            try {
                const response = await fetch('/signin', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ username, password })
                });

                const data = await response.json();

                if (response.ok) {
                    // Store token and redirect to dashboard
                    localStorage.setItem('token', data.token);
                    showMessage('Login successful! Redirecting...', 'success');

                    setTimeout(() => {
                        window.location.href = '/dashboard';
                    }, 1000);
                } else {
                    showMessage(data.message || 'Login failed', 'error');
                }
            } catch (error) {
                showMessage('Network error. Please try again.', 'error');
                console.error('Login error:', error);
            } finally {
                // Reset button
                signinBtn.innerHTML = originalText;
                signinBtn.disabled = false;
            }
        });

        // Check if already logged in
        const existingToken = localStorage.getItem('token');
        if (existingToken) {
            // Redirect to dashboard if token exists
            window.location.href = '/dashboard';
        }
    </script>
</body>
</html>"""
    return Response(content=html_content, media_type="text/html")

@app.get("/dashboard")
def dashboard():
    html_content = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Dashboard - Voice CAPTCHA</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
        .header { background: rgba(255, 255, 255, 0.95); backdrop-filter: blur(10px); padding: 20px 0; box-shadow: 0 2px 20px rgba(0,0,0,0.1); position: sticky; top: 0; z-index: 100; }
        .header-content { max-width: 1200px; margin: 0 auto; padding: 0 20px; display: flex; justify-content: space-between; align-items: center; }
        .logo { font-size: 24px; font-weight: 700; color: #333; display: flex; align-items: center; gap: 10px; }
        .user-info { display: flex; align-items: center; gap: 15px; color: #666; }
        .logout-btn { background: linear-gradient(135deg, #ff6b6b 0%, #ee5a52 100%); color: white; border: none; padding: 8px 16px; border-radius: 6px; cursor: pointer; font-weight: 600; transition: all 0.3s ease; }
        .logout-btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(255, 107, 107, 0.3); }
        .container { max-width: 1200px; margin: 40px auto; padding: 0 20px; }
        .welcome-section { background: white; padding: 40px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); margin-bottom: 30px; text-align: center; }
        .welcome-section h1 { color: #333; margin-bottom: 10px; font-size: 32px; }
        .welcome-section p { color: #666; font-size: 18px; }
        .dashboard-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 30px; margin-bottom: 30px; }
        .card { background: white; padding: 30px; border-radius: 15px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); transition: transform 0.3s ease, box-shadow 0.3s ease; }
        .card:hover { transform: translateY(-5px); box-shadow: 0 20px 40px rgba(0,0,0,0.15); }
        .card h2 { color: #333; margin-bottom: 20px; font-size: 24px; display: flex; align-items: center; gap: 10px; }
        .form-group { margin-bottom: 20px; }
        .form-group label { display: block; margin-bottom: 8px; font-weight: 600; color: #333; font-size: 14px; }
        .form-group input, .form-group textarea { width: 100%; padding: 12px 15px; border: 2px solid #e1e5e9; border-radius: 8px; box-sizing: border-box; font-size: 16px; transition: border-color 0.3s ease; }
        .form-group input:focus, .form-group textarea:focus { outline: none; border-color: #667eea; box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1); }
        .form-group textarea { resize: vertical; min-height: 120px; }
        .btn { width: 100%; padding: 12px 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; border-radius: 8px; cursor: pointer; font-size: 16px; font-weight: 600; transition: all 0.3s ease; margin-top: 10px; }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.3); }
        .btn:active { transform: translateY(0); }
        .result-box { margin-top: 15px; padding: 15px; background: #f8f9fa; border-radius: 8px; border-left: 4px solid #667eea; font-weight: 500; min-height: 50px; display: flex; align-items: center; }
        .message { position: fixed; top: 20px; right: 20px; padding: 15px 20px; border-radius: 8px; font-weight: 500; z-index: 1000; max-width: 400px; box-shadow: 0 5px 15px rgba(0,0,0,0.2); transform: translateX(420px); transition: transform 0.3s ease; }
        .message.show { transform: translateX(0); }
        .message.success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .message.error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        .loading { display: inline-block; width: 20px; height: 20px; border: 3px solid #f3f3f3; border-top: 3px solid #667eea; border-radius: 50%; animation: spin 1s linear infinite; margin-right: 10px; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .token-display { background: #f8f9fa; border: 1px solid #e1e5e9; border-radius: 8px; padding: 15px; font-family: 'Courier New', monospace; font-size: 12px; word-break: break-all; line-height: 1.4; max-height: 150px; overflow-y: auto; }
        @media (max-width: 768px) { .dashboard-grid { grid-template-columns: 1fr; } .header-content { flex-direction: column; gap: 15px; } .container { padding: 0 15px; } .welcome-section, .card { padding: 20px; } }
    </style>
</head>
<body>
    <div class="header">
        <div class="header-content">
            <div class="logo">🔐 SecureAuth</div>
            <div class="user-info">
                <span>Welcome, <strong id="username">User</strong></span>
                <button class="logout-btn" id="logoutBtn">🚪 Logout</button>
            </div>
        </div>
    </div>

    <div class="container">
        <div class="welcome-section">
            <h1>🎉 Welcome to Your Dashboard</h1>
            <p>You are successfully authenticated. Manage your voice captcha settings below.</p>
        </div>

        <div class="dashboard-grid">
            <div class="card">
                <h2>🔑 JWT Token</h2>
                <div class="form-group">
                    <label>Your JWT Token:</label>
                    <div class="token-display" id="tokenDisplay">Loading token...</div>
                </div>
            </div>

            <div class="card">
                <h2>⚙️ Voice CAPTCHA Config</h2>
                <div class="form-group">
                    <button class="btn" id="getConfigBtn" style="background: linear-gradient(135deg, #17a2b8 0%, #138496 100%);">📋 Load Config</button>
                    <div class="result-box" id="configBox">Click "Load Config" to see current settings</div>
                </div>
                <div class="form-group">
                    <label for="captchaLength">Captcha Length:</label>
                    <input type="number" id="captchaLength" placeholder="e.g., 5" min="3" max="10">
                </div>
                <div class="form-group">
                    <label for="retryAttempts">Retry Attempts:</label>
                    <input type="number" id="retryAttempts" placeholder="e.g., 3" min="0">
                </div>
                <div class="form-group">
                    <label for="promptFile">Prompt File Path:</label>
                    <input type="text" id="promptFile" placeholder="e.g., /sounds/prompt.wav">
                </div>
                <button class="btn" id="updateConfigBtn" style="background: linear-gradient(135deg, #ffc107 0%, #e0a800 100%);">💾 Update Config</button>
            </div>
        </div>
    </div>

    <div id="message" class="message"></div>

    <script>
        let token = localStorage.getItem('token');
        let currentUser = 'User';

        // Check authentication on page load
        if (!token) {
            window.location.href = '/';
        }

        function showMessage(text, type) {
            const messageDiv = document.getElementById('message');
            messageDiv.textContent = text;
            messageDiv.className = `message ${type} show`;
            setTimeout(() => {
                messageDiv.className = 'message';
            }, 4000);
        }

        function updateTokenDisplay() {
            const tokenDisplay = document.getElementById('tokenDisplay');
            if (token) {
                tokenDisplay.textContent = token;
            } else {
                tokenDisplay.textContent = 'No token available';
            }
        }

        function decodeToken(token) {
            try {
                const payload = JSON.parse(atob(token.split('.')[1]));
                return payload;
            } catch (e) {
                return null;
            }
        }

        // Initialize page
        function initializePage() {
            updateTokenDisplay();
            // Extract username from token
            if (token) {
                const payload = decodeToken(token);
                if (payload && payload.sub) {
                    currentUser = payload.sub;
                    document.getElementById('username').textContent = currentUser;
                }
            }
        }

        // Logout functionality
        document.getElementById('logoutBtn').addEventListener('click', () => {
            localStorage.removeItem('token');
            token = null;
            window.location.href = '/';
        });

        // Load configuration functionality
        document.getElementById('getConfigBtn').addEventListener('click', async () => {
            const configBtn = document.getElementById('getConfigBtn');
            const configBox = document.getElementById('configBox');
            const originalText = configBtn.textContent;

            configBtn.innerHTML = '<div class="loading"></div>Loading...';
            configBtn.disabled = true;
            configBox.innerHTML = '<div class="loading"></div>Loading configuration...';

            try {
                const response = await fetch('/api/v1/config');
                if (!response) return;

                if (response.ok) {
                    const config = await response.json();
                    // Populate form fields
                    document.getElementById('captchaLength').value = config.captcha_length || '';
                    document.getElementById('retryAttempts').value = config.retry_attempts || '';
                    document.getElementById('promptFile').value = config.prompt_wav_path || '';
                    configBox.innerHTML = `✅ Configuration loaded successfully!<br><strong>Length:</strong> ${config.captcha_length}<br><strong>Retries:</strong> ${config.retry_attempts}<br><strong>Path:</strong> ${config.prompt_wav_path}`;
                    showMessage('✅ Configuration loaded successfully!', 'success');
                } else {
                    const errorData = await response.text();
                    configBox.textContent = '❌ Failed to load configuration';
                    showMessage('❌ Failed to load configuration: ' + errorData, 'error');
                }
            } catch (error) {
                configBox.textContent = '❌ Error loading configuration';
                showMessage('❌ Error loading configuration. Please try again.', 'error');
            } finally {
                configBtn.innerHTML = originalText;
                configBtn.disabled = false;
            }
        });

        // Update configuration functionality
        document.getElementById('updateConfigBtn').addEventListener('click', async () => {
            const captchaLength = document.getElementById('captchaLength').value;
            const retryAttempts = document.getElementById('retryAttempts').value;
            const promptFile = document.getElementById('promptFile').value;

            if (!captchaLength || !retryAttempts || !promptFile) {
                showMessage('Please fill in all configuration fields', 'error');
                return;
            }

            // Validate limits
            if (captchaLength > 5) {
                showMessage('Captcha length cannot exceed 5', 'error');
                return;
            }
            if (retryAttempts > 3) {
                showMessage('Retry attempts cannot exceed 3', 'error');
                return;
            }

            const updateBtn = document.getElementById('updateConfigBtn');
            const originalText = updateBtn.textContent;

            updateBtn.innerHTML = '<div class="loading"></div>Updating...';
            updateBtn.disabled = true;

            try {
                const response = await fetch('/api/v1/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        captcha_length: parseInt(captchaLength),
                        retry_attempts: parseInt(retryAttempts),
                        prompt_file: promptFile
                    })
                });

                if (!response) return;

                if (response.ok) {
                    const result = await response.json();
                    showMessage('✅ Configuration updated successfully!', 'success');
                    // Reload config to show updated values
                    document.getElementById('getConfigBtn').click();
                } else {
                    const errorData = await response.text();
                    showMessage('❌ Failed to update configuration: ' + errorData, 'error');
                }
            } catch (error) {
                showMessage('❌ Error updating configuration. Please try again.', 'error');
            } finally {
                updateBtn.innerHTML = originalText;
                updateBtn.disabled = false;
            }
        });

        // Initialize the page
        initializePage();
    </script>
</body>
</html>"""
    return Response(content=html_content, media_type="text/html")

@app.get("/api/v1/config")
def get_config_endpoint():
    """Get current configuration from database"""
    config = get_config()
    return config

@app.post("/api/v1/config")
def update_config_endpoint(data: dict):
    """Update configuration in database"""
    print(f"DEBUG: Received data: {data}")  # Debug logging
    captcha_length = data.get("captcha_length", 8)
    retry_attempts = data.get("retry_attempts", 10)
    prompt_file = data.get("prompt_file", "/sounds/new.wav")

    print(f"DEBUG: Updating config - length: {captcha_length}, retries: {retry_attempts}, path: {prompt_file}")  # Debug logging

    if update_config(captcha_length, retry_attempts, prompt_file):
        print("DEBUG: Update successful")  # Debug logging
        return {"success": True, "message": "Configuration updated successfully"}
    else:
        print("DEBUG: Update failed")  # Debug logging
        return {"success": False, "message": "Failed to update configuration"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
