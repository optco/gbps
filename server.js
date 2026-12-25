import express from 'express';
import path from 'path';
import { fileURLToPath } from 'url';
import { probeFileSizes, SafeFetchError, scanTargetUrl } from './lib/scanner.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
app.set('trust proxy', 1);
app.use(express.json({ limit: '32kb' }));

const PORT = Number(process.env.PORT) || 3000;

// Lightweight per-IP sliding-window rate limiter for scan/probe endpoints
const RATE_WINDOW_MS = 60_000;
const RATE_MAX_REQUESTS = 30;
const rateBuckets = new Map();

function checkRateLimit(req, res, next) {
  const ip = req.ip || req.socket?.remoteAddress || 'unknown';
  const now = Date.now();
  let hits = rateBuckets.get(ip);
  if (!hits) {
    hits = [];
    rateBuckets.set(ip, hits);
  }
  while (hits.length && now - hits[0] > RATE_WINDOW_MS) {
    hits.shift();
  }
  if (hits.length >= RATE_MAX_REQUESTS) {
    res.status(429).json({ error: 'Too many requests. Please wait a moment and try again.' });
    return;
  }
  hits.push(now);
  if (rateBuckets.size > 500) {
    for (const [key, list] of rateBuckets) {
      if (!list.length || now - list[list.length - 1] > RATE_WINDOW_MS) {
        rateBuckets.delete(key);
      }
    }
  }
  next();
}

// Block direct static access to server internals
app.use((req, res, next) => {
  const p = req.path.toLowerCase();
  if (p.startsWith('/lib/') || p === '/server.js' || p === '/package.json' || p === '/bun.lock') {
    res.status(404).sendFile(path.join(__dirname, '404.html'));
    return;
  }
  next();
});

app.get('/api/fetch-files', checkRateLimit, async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const rawUrl = typeof req.query.url === 'string' ? req.query.url : '';
  if (!rawUrl.trim()) {
    res.status(400).json({ error: 'Please paste a website or GitHub URL.' });
    return;
  }
  try {
    const result = await scanTargetUrl(rawUrl);
    res.json(result);
  } catch (err) {
    if (err instanceof SafeFetchError) {
      res.status(err.status).json({ error: err.message });
      return;
    }
    res.status(500).json({ error: 'Unable to scan that link right now.' });
  }
});

app.post('/api/probe-sizes', checkRateLimit, async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  try {
    const result = await probeFileSizes(req.body?.urls);
    res.json(result);
  } catch (err) {
    if (err instanceof SafeFetchError) {
      res.status(err.status).json({ error: err.message });
      return;
    }
    res.status(500).json({ error: 'Unable to inspect file sizes right now.' });
  }
});

app.use(express.static(__dirname, { extensions: ['html'] }));

app.use((req, res) => {
  res.status(404).sendFile(path.join(__dirname, '404.html'));
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server listening on http://0.0.0.0:${PORT}`);
});
