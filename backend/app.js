const express = require('express');
const jwt = require('jsonwebtoken');
const cors = require('cors');
const path = require('path');

const app = express();
app.use(express.json());
app.use(cors());

let data = 'initial value';
const secret = 'secretkey';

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

app.listen(3000, () => console.log('Server running on port 3000'));
