const express = require('express');
const jwt = require('jsonwebtoken');
const cors = require('cors');
const path = require('path');

const app = express();
app.use(express.json());
app.use(cors());

let data = 'initial value';
const secret = 'secretkey';

app.post('/signin', (req, res) => {
  console.log('Signin request received:', req.body);
  const { username, password } = req.body;
  if (username === 'admin' && password === 'password') {
    const token = jwt.sign({ user: username }, secret, { expiresIn: '1h' });
    console.log('Signin successful for user:', username);
    res.json({ token, message: 'Sign in successful' });
  } else {
    console.log('Invalid credentials for user:', username);
    res.status(401).json({ message: 'Invalid credentials' });
  }
});

app.post('/signout', (req, res) => {
  // For JWT, sign out is handled client-side by removing token
  res.json({ message: 'Sign out successful' });
});

app.post('/refresh-token', (req, res) => {
  const auth = req.headers.authorization;
  if (!auth) return res.status(401).send('No token');

  const token = auth.split(' ')[1];
  try {
    // Verify the existing token
    const decoded = jwt.verify(token, secret);

    // Generate a new token with fresh expiry
    const newToken = jwt.sign({ user: decoded.user }, secret, { expiresIn: '1h' });

    res.json({
      token: newToken,
      message: 'Token refreshed successfully',
      expiresIn: 3600 // 1 hour in seconds
    });
  } catch (err) {
    res.status(401).send('Invalid token');
  }
});

app.post('/generate-token', (req, res) => {
  const token = jwt.sign({ user: 'user1' }, secret, { expiresIn: '1h' });
  res.json({ token });
});

app.post('/data', (req, res) => {
  const auth = req.headers.authorization;
  if (!auth) return res.status(401).send('No token');
  const token = auth.split(' ')[1];
  try {
    jwt.verify(token, secret);
    data = req.body.value;
    res.send('Data saved');
  } catch (err) {
    res.status(401).send('Invalid token');
  }
});

app.get('/data', (req, res) => {
  const auth = req.headers.authorization;
  if (!auth) return res.status(401).send('No token');
  const token = auth.split(' ')[1];
  try {
    jwt.verify(token, secret);
    res.json({ value: data });
  } catch (err) {
    res.status(401).send('Invalid token');
  }
});

app.get('/', (req, res) => {
  res.sendFile(path.join(__dirname, '../frontend/index.html'));
});

app.get('/dashboard', (req, res) => {
  res.sendFile(path.join(__dirname, '../frontend/dashboard.html'));
});

app.get('/api/status', (req, res) => {
  res.json({
    status: 'running',
    timestamp: new Date().toISOString(),
    version: '1.0.0',
    endpoints: [
      'GET /',
      'GET /dashboard',
      'POST /signin',
      'POST /signout',
      'GET /data',
      'POST /data',
      'POST /refresh-token',
      'GET /api/status'
    ]
  });
});

app.get('/api/users', (req, res) => {
  // Mock user list for testing
  res.json({
    users: [
      { id: 1, username: 'admin', email: 'admin@example.com', role: 'admin' },
      { id: 2, username: 'user', email: 'user@example.com', role: 'user' }
    ]
  });
});

app.post('/api/echo', (req, res) => {
  res.json({
    received: req.body,
    timestamp: new Date().toISOString(),
    headers: req.headers
  });
});

app.listen(3000, () => console.log('Server running on port 3000'));
