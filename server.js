import express from 'express';
import path from 'path';
import { fileURLToPath } from 'url';
import {
  isAllowedDownloadExtension,
  probeFileSizes,
  SafeFetchError,
  safeFetchBuffer,
  scanTargetUrl,
} from './lib/scanner.js';
import { buildZipBuffer, sanitizeZipEntryName } from './lib/zip.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
app.set('trust proxy', 1);
app.use(express.json({ limit: '64kb' }));

const PORT = Number(process.env.PORT) || 3000;

const MAX_ZIP_ITEMS = 25;
const MAX_ZIP_SINGLE_BYTES = 25 * 1024 * 1024;
const MAX_ZIP_TOTAL_BYTES = 80 * 1024 * 1024;

// Lightweight per-IP sliding-window rate limiter
function createRateLimiter(maxRequests, windowMs = 60_000) {
  const buckets = new Map();
  return function rateLimit(req, res, next) {
    const ip = req.ip || req.socket?.remoteAddress || 'unknown';
    const now = Date.now();
    let hits = buckets.get(ip);
    if (!hits) {
      hits = [];
      buckets.set(ip, hits);
    }
    while (hits.length && now - hits[0] > windowMs) {
      hits.shift();
    }
    if (hits.length >= maxRequests) {
      res.status(429).json({ error: 'Too many requests. Please wait a moment and try again.' });
      return;
    }
    hits.push(now);
    if (buckets.size > 500) {
      for (const [key, list] of buckets) {
        if (!list.length || now - list[list.length - 1] > windowMs) {
          buckets.delete(key);
        }
      }
    }
    next();
  };
}

const scanLimit = createRateLimiter(30);
const zipLimit = createRateLimiter(12);

// Block direct static access to server internals
app.use((req, res, next) => {
  const p = req.path.toLowerCase();
  if (p.startsWith('/lib/') || p === '/server.js' || p === '/package.json' || p === '/bun.lock') {
    res.status(404).sendFile(path.join(__dirname, '404.html'));
    return;
  }
  next();
});

app.get('/api/fetch-files', scanLimit, async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const rawUrl = typeof req.query.url === 'string' ? req.query.url : '';
  const mode = req.query.mode === 'media' ? 'media' : 'files';
  if (!rawUrl.trim()) {
    res.status(400).json({ error: 'Please paste a website or GitHub URL.' });
    return;
  }
  try {
    const result = await scanTargetUrl(rawUrl, mode);
    res.json(result);
  } catch (err) {
    if (err instanceof SafeFetchError) {
      res.status(err.status).json({ error: err.message });
      return;
    }
    res.status(500).json({ error: 'Unable to scan that link right now.' });
  }
});

app.post('/api/probe-sizes', scanLimit, async (req, res) => {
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

app.post('/api/download-zip', zipLimit, async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  const rawItems = Array.isArray(req.body?.items) ? req.body.items : null;
  if (!rawItems || rawItems.length === 0) {
    res.status(400).json({ error: 'Select at least one file to download.' });
    return;
  }

  const candidates = [];
  const seen = new Set();
  for (const item of rawItems) {
    if (!item || typeof item.url !== 'string') continue;
    const url = item.url.trim();
    if (!url || seen.has(url)) continue;
    if (!isAllowedDownloadExtension(url) && !(typeof item.name === 'string' && isAllowedDownloadExtension(item.name))) {
      continue;
    }
    seen.add(url);
    candidates.push({ url, name: typeof item.name === 'string' ? item.name : '' });
    if (candidates.length >= MAX_ZIP_ITEMS) break;
  }

  if (candidates.length === 0) {
    res.status(400).json({ error: 'No supported downloadable files were selected.' });
    return;
  }

  const entries = [];
  const usedNames = new Set();
  let totalBytes = 0;
  let skipped = 0;

  for (const item of candidates) {
    if (totalBytes >= MAX_ZIP_TOTAL_BYTES) {
      skipped++;
      continue;
    }
    try {
      const remaining = MAX_ZIP_TOTAL_BYTES - totalBytes;
      const fetched = await safeFetchBuffer(item.url, {
        maxBytes: Math.min(MAX_ZIP_SINGLE_BYTES, remaining),
        timeoutMs: 8000,
      });
      if (!fetched || !fetched.data || fetched.data.length === 0) {
        skipped++;
        continue;
      }
      totalBytes += fetched.data.length;
      const fallbackName = item.name || item.url.split('/').pop()?.split('?')[0] || 'file';
      const entryName = sanitizeZipEntryName(fallbackName, usedNames);
      entries.push({ name: entryName, data: fetched.data });
    } catch {
      skipped++;
    }
  }

  if (entries.length === 0) {
    res.status(422).json({
      error: 'Selected files could not be bundled (they may exceed the 25 MB per-file ZIP limit or block automated downloads). Try downloading them individually.',
    });
    return;
  }

  const zipBuf = buildZipBuffer(entries);
  const rawBundle = typeof req.body?.bundleName === 'string' ? req.body.bundleName : 'gbps-fetch-files';
  const safeBundle = rawBundle.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 48) || 'gbps-fetch-files';

  res.setHeader('Content-Type', 'application/zip');
  res.setHeader('Content-Disposition', `attachment; filename="${safeBundle}.zip"`);
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Skipped-Count', String(skipped));
  res.setHeader('X-Included-Count', String(entries.length));
  res.setHeader('Content-Length', String(zipBuf.length));
  res.end(zipBuf);
});

app.get(['/apps', '/apps/'], (req, res) => {
  res.sendFile(path.join(__dirname, 'apps.html'));
});

app.get(['/fastpad', '/fastpad/'], (req, res) => {
  res.sendFile(path.join(__dirname, 'fastpad.html'));
});

app.use(express.static(__dirname, { extensions: ['html'] }));

app.use((req, res) => {
  res.status(404).sendFile(path.join(__dirname, '404.html'));
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server listening on http://0.0.0.0:${PORT}`);
});
