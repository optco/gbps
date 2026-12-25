import dns from 'node:dns';
import http from 'node:http';
import https from 'node:https';
import net from 'node:net';

const USER_AGENT = 'Mozilla/5.0 (compatible; gbps-fetch/1.0; +https://gbps.me/fetch)';
const MAX_REDIRECTS = 4;
const MAX_BODY_BYTES = 2.5 * 1024 * 1024;
const FETCH_TIMEOUT_MS = 9500;
const PROBE_TIMEOUT_MS = 3500;
const MAX_FILES = 250;
const MAX_PROBE_URLS = 40;

// Compound extensions MUST appear before single extensions
const COMPOUND_EXTENSIONS = [
  'pkg.tar.zst',
  'pkg.tar.xz',
  'tar.gz',
  'tar.xz',
  'tar.bz2',
  'tar.zst',
  'tar.lzma',
  'tar.lz',
  'appxbundle',
  'msixbundle',
];

const EXTENSION_META = new Map([
  // Windows
  ['exe', { platform: 'Windows', category: 'installer', weight: 100 }],
  ['msi', { platform: 'Windows', category: 'installer', weight: 98 }],
  ['msix', { platform: 'Windows', category: 'installer', weight: 96 }],
  ['msixbundle', { platform: 'Windows', category: 'installer', weight: 96 }],
  ['appx', { platform: 'Windows', category: 'installer', weight: 94 }],
  ['appxbundle', { platform: 'Windows', category: 'installer', weight: 94 }],
  ['nupkg', { platform: 'Windows', category: 'package', weight: 60 }],
  ['bat', { platform: 'Windows', category: 'script', weight: 45 }],
  ['cmd', { platform: 'Windows', category: 'script', weight: 45 }],
  ['ps1', { platform: 'Windows', category: 'script', weight: 45 }],
  ['cab', { platform: 'Windows', category: 'archive', weight: 50 }],

  // macOS
  ['dmg', { platform: 'macOS', category: 'installer', weight: 100 }],
  ['pkg', { platform: 'macOS', category: 'installer', weight: 98 }],
  ['mpkg', { platform: 'macOS', category: 'installer', weight: 94 }],

  // Linux
  ['appimage', { platform: 'Linux', category: 'installer', weight: 100 }],
  ['deb', { platform: 'Linux', category: 'installer', weight: 98 }],
  ['rpm', { platform: 'Linux', category: 'installer', weight: 96 }],
  ['flatpak', { platform: 'Linux', category: 'installer', weight: 92 }],
  ['flatpakref', { platform: 'Linux', category: 'installer', weight: 85 }],
  ['snap', { platform: 'Linux', category: 'installer', weight: 90 }],
  ['pkg.tar.zst', { platform: 'Linux', category: 'package', weight: 88 }],
  ['pkg.tar.xz', { platform: 'Linux', category: 'package', weight: 88 }],
  ['pac', { platform: 'Linux', category: 'package', weight: 80 }],
  ['run', { platform: 'Linux', category: 'installer', weight: 82 }],
  ['sh', { platform: 'Linux', category: 'script', weight: 40 }],
  ['bin', { platform: 'Linux', category: 'installer', weight: 70 }],

  // Android / Mobile
  ['apk', { platform: 'Android', category: 'installer', weight: 100 }],
  ['xapk', { platform: 'Android', category: 'installer', weight: 95 }],
  ['apkm', { platform: 'Android', category: 'installer', weight: 92 }],
  ['apks', { platform: 'Android', category: 'installer', weight: 90 }],
  ['aab', { platform: 'Android', category: 'package', weight: 72 }],
  ['ipa', { platform: 'iOS', category: 'installer', weight: 96 }],

  // Archives
  ['zip', { platform: 'Archive', category: 'archive', weight: 78 }],
  ['7z', { platform: 'Archive', category: 'archive', weight: 80 }],
  ['rar', { platform: 'Archive', category: 'archive', weight: 72 }],
  ['tar.gz', { platform: 'Archive', category: 'archive', weight: 74 }],
  ['tgz', { platform: 'Archive', category: 'archive', weight: 74 }],
  ['tar.xz', { platform: 'Archive', category: 'archive', weight: 74 }],
  ['txz', { platform: 'Archive', category: 'archive', weight: 74 }],
  ['tar.bz2', { platform: 'Archive', category: 'archive', weight: 70 }],
  ['tbz2', { platform: 'Archive', category: 'archive', weight: 70 }],
  ['tar.zst', { platform: 'Archive', category: 'archive', weight: 72 }],
  ['tar.lzma', { platform: 'Archive', category: 'archive', weight: 65 }],
  ['tar.lz', { platform: 'Archive', category: 'archive', weight: 65 }],
  ['tar', { platform: 'Archive', category: 'archive', weight: 62 }],
  ['gz', { platform: 'Archive', category: 'archive', weight: 58 }],
  ['bz2', { platform: 'Archive', category: 'archive', weight: 55 }],
  ['xz', { platform: 'Archive', category: 'archive', weight: 58 }],
  ['zst', { platform: 'Archive', category: 'archive', weight: 58 }],

  // Disk Images / VM
  ['iso', { platform: 'Disk Image', category: 'image', weight: 88 }],
  ['img', { platform: 'Disk Image', category: 'image', weight: 84 }],
  ['vhd', { platform: 'Disk Image', category: 'image', weight: 76 }],
  ['vhdx', { platform: 'Disk Image', category: 'image', weight: 78 }],
  ['ova', { platform: 'Disk Image', category: 'image', weight: 76 }],
  ['ovf', { platform: 'Disk Image', category: 'image', weight: 70 }],
  ['qcow2', { platform: 'Disk Image', category: 'image', weight: 76 }],
  ['vmdk', { platform: 'Disk Image', category: 'image', weight: 74 }],

  // Cross-platform packages / plugins
  ['jar', { platform: 'Cross-Platform', category: 'package', weight: 74 }],
  ['war', { platform: 'Cross-Platform', category: 'package', weight: 64 }],
  ['whl', { platform: 'Cross-Platform', category: 'package', weight: 68 }],
  ['vsix', { platform: 'Cross-Platform', category: 'package', weight: 72 }],
  ['crx', { platform: 'Cross-Platform', category: 'package', weight: 68 }],
  ['xpi', { platform: 'Cross-Platform', category: 'package', weight: 68 }],
  ['gem', { platform: 'Cross-Platform', category: 'package', weight: 60 }],

  // Checksums / Signatures (muted & toggleable)
  ['sha256', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sha512', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sha1', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['md5', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sha256sum', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sha512sum', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sha256sums', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sig', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['asc', { platform: 'Checksum', category: 'checksum', weight: 10 }],
  ['sum', { platform: 'Checksum', category: 'checksum', weight: 10 }],
]);

const MEDIA_EXTENSION_META = new Map([
  // Images
  ['jpg', { platform: 'Images', category: 'image-media', weight: 90 }],
  ['jpeg', { platform: 'Images', category: 'image-media', weight: 90 }],
  ['png', { platform: 'Images', category: 'image-media', weight: 92 }],
  ['webp', { platform: 'Images', category: 'image-media', weight: 90 }],
  ['avif', { platform: 'Images', category: 'image-media', weight: 92 }],
  ['gif', { platform: 'Images', category: 'image-media', weight: 84 }],
  ['svg', { platform: 'Images', category: 'image-media', weight: 78 }],
  ['bmp', { platform: 'Images', category: 'image-media', weight: 70 }],
  ['tiff', { platform: 'Images', category: 'image-media', weight: 74 }],
  ['tif', { platform: 'Images', category: 'image-media', weight: 74 }],
  ['heic', { platform: 'Images', category: 'image-media', weight: 86 }],
  ['heif', { platform: 'Images', category: 'image-media', weight: 86 }],
  ['ico', { platform: 'Images', category: 'image-media', weight: 40 }],

  // Video
  ['mp4', { platform: 'Video', category: 'video-media', weight: 100 }],
  ['webm', { platform: 'Video', category: 'video-media', weight: 96 }],
  ['mkv', { platform: 'Video', category: 'video-media', weight: 98 }],
  ['mov', { platform: 'Video', category: 'video-media', weight: 95 }],
  ['m4v', { platform: 'Video', category: 'video-media', weight: 92 }],
  ['avi', { platform: 'Video', category: 'video-media', weight: 88 }],
  ['ogv', { platform: 'Video', category: 'video-media', weight: 84 }],
  ['wmv', { platform: 'Video', category: 'video-media', weight: 82 }],
  ['flv', { platform: 'Video', category: 'video-media', weight: 76 }],
  ['ts', { platform: 'Video', category: 'video-media', weight: 72 }],
  ['m3u8', { platform: 'Video', category: 'video-media', weight: 70 }],

  // Audio
  ['mp3', { platform: 'Audio', category: 'audio-media', weight: 98 }],
  ['flac', { platform: 'Audio', category: 'audio-media', weight: 100 }],
  ['wav', { platform: 'Audio', category: 'audio-media', weight: 96 }],
  ['m4a', { platform: 'Audio', category: 'audio-media', weight: 94 }],
  ['aac', { platform: 'Audio', category: 'audio-media', weight: 92 }],
  ['ogg', { platform: 'Audio', category: 'audio-media', weight: 90 }],
  ['oga', { platform: 'Audio', category: 'audio-media', weight: 88 }],
  ['opus', { platform: 'Audio', category: 'audio-media', weight: 92 }],
  ['aiff', { platform: 'Audio', category: 'audio-media', weight: 88 }],
  ['wma', { platform: 'Audio', category: 'audio-media', weight: 80 }],
  ['mid', { platform: 'Audio', category: 'audio-media', weight: 68 }],
  ['midi', { platform: 'Audio', category: 'audio-media', weight: 68 }],
]);

const CHECKSUM_NAME_RE = /^(sha(1|256|512)sums?|md5sums?|checksums?)(\.txt)?$/i;
const TRACKING_PIXEL_RE = /(^|[-_/])(1x1|pixel|spacer|blank|transparent|beacon|analytics)\.(gif|png|jpe?g|webp)$/i;
const BINARY_CONTENT_TYPE_RE =
  /^(application\/(x-msdownload|x-msi|x-ms-installer|octet-stream|zip|x-zip-compressed|x-7z-compressed|x-rar-compressed|x-tar|gzip|x-gzip|x-xz|x-bzip2|x-apple-diskimage|vnd\.android\.package-archive|x-debian-package|x-rpm|java-archive|x-iso9660-image)|binary\/octet-stream|image\/|video\/|audio\/)/i;

const FORBIDDEN_HOSTNAMES = new Set([
  'localhost',
  'localhost.localdomain',
  'metadata',
  'metadata.google.internal',
  'metadata.goog',
]);

const GITHUB_RESERVED = new Set([
  'about', 'collections', 'contact', 'customer-stories', 'enterprise', 'events',
  'explore', 'features', 'issues', 'login', 'marketplace', 'new', 'notifications',
  'organizations', 'orgs', 'pricing', 'pulls', 'search', 'security', 'settings',
  'signup', 'sponsors', 'topics', 'trending', 'users',
]);

export class SafeFetchError extends Error {
  constructor(message, status = 400) {
    super(message);
    this.name = 'SafeFetchError';
    this.status = status;
  }
}

function isPrivateIPv4(ip) {
  const parts = ip.split('.').map(Number);
  if (parts.length !== 4 || parts.some((n) => !Number.isInteger(n) || n < 0 || n > 255)) {
    return true;
  }
  const [a, b, c] = parts;
  if (a === 0) return true; // 0.0.0.0/8
  if (a === 10) return true; // 10.0.0.0/8
  if (a === 100 && b >= 64 && b <= 127) return true; // 100.64.0.0/10 CGNAT
  if (a === 127) return true; // 127.0.0.0/8 loopback
  if (a === 169 && b === 254) return true; // 169.254.0.0/16 link-local / metadata
  if (a === 172 && b >= 16 && b <= 31) return true; // 172.16.0.0/12
  if (a === 192 && b === 0 && (c === 0 || c === 2)) return true; // 192.0.0.0/24, 192.0.2.0/24
  if (a === 192 && b === 168) return true; // 192.168.0.0/16
  if (a === 198 && (b === 18 || b === 19)) return true; // 198.18.0.0/15 benchmark
  if (a === 198 && b === 51 && c === 100) return true; // TEST-NET-2
  if (a === 203 && b === 0 && c === 113) return true; // TEST-NET-3
  if (a >= 224) return true; // multicast & reserved
  return false;
}

function isPrivateIPv6(rawIp) {
  const ip = rawIp.toLowerCase().split('%')[0];
  if (ip === '::' || ip === '::1') return true;
  if (ip.startsWith('::ffff:')) {
    const mapped = ip.slice(7);
    if (net.isIPv4(mapped)) return isPrivateIPv4(mapped);
    // Handle hex-mapped IPv4 (e.g. ::ffff:7f00:1)
    const hexParts = mapped.split(':');
    if (hexParts.length === 2) {
      const hi = parseInt(hexParts[0], 16);
      const lo = parseInt(hexParts[1], 16);
      if (!Number.isNaN(hi) && !Number.isNaN(lo)) {
        const ipv4 = `${(hi >> 8) & 255}.${hi & 255}.${(lo >> 8) & 255}.${lo & 255}`;
        return isPrivateIPv4(ipv4);
      }
    }
    return true;
  }
  if (/^(fc|fd)/i.test(ip)) return true; // fc00::/7 unique local
  if (/^fe[89ab]/i.test(ip)) return true; // fe80::/10 link-local
  if (/^ff/i.test(ip)) return true; // ff00::/8 multicast
  if (/^2001:0?db8:/i.test(ip)) return true; // documentation
  if (/^64:ff9b:/i.test(ip)) return true; // NAT64 well-known prefix
  if (/^100::/i.test(ip)) return true; // discard-only
  return false;
}

function isPublicIp(address) {
  const family = net.isIP(address);
  if (family === 4) return !isPrivateIPv4(address);
  if (family === 6) return !isPrivateIPv6(address);
  return false;
}

export function normalizeInputUrl(raw) {
  if (typeof raw !== 'string') {
    throw new SafeFetchError('Please enter a website or GitHub URL.', 400);
  }
  let trimmed = raw.trim();
  if (!trimmed) {
    throw new SafeFetchError('Please enter a website or GitHub URL.', 400);
  }
  if (trimmed.length > 2048) {
    throw new SafeFetchError('URL is too long.', 400);
  }
  // Support shorthand like "github.com/owner/repo" or "owner/repo"
  if (!/^[a-zA-Z][a-zA-Z\d+\-.]*:\/\//.test(trimmed)) {
    if (/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(trimmed) && !trimmed.includes('.')) {
      trimmed = `https://github.com/${trimmed}`;
    } else {
      trimmed = `https://${trimmed}`;
    }
  }
  let parsed;
  try {
    parsed = new URL(trimmed);
  } catch {
    throw new SafeFetchError('That does not look like a valid URL.', 400);
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new SafeFetchError('Only http and https links are supported.', 400);
  }
  if (parsed.username || parsed.password) {
    throw new SafeFetchError('URLs with embedded credentials are not allowed.', 400);
  }
  const hostname = parsed.hostname.toLowerCase().replace(/^\[|\]$/g, '').replace(/\.$/, '');
  if (!hostname || FORBIDDEN_HOSTNAMES.has(hostname) || hostname.endsWith('.localhost') || hostname.endsWith('.local') || hostname.endsWith('.internal')) {
    throw new SafeFetchError('That host cannot be scanned.', 400);
  }
  if (net.isIP(hostname) && !isPublicIp(hostname)) {
    throw new SafeFetchError('Private or local network addresses cannot be scanned.', 400);
  }
  return parsed;
}

function isSafeHttpHref(raw) {
  if (typeof raw !== 'string') return false;
  try {
    const u = new URL(raw);
    return u.protocol === 'http:' || u.protocol === 'https:';
  } catch {
    return false;
  }
}

async function resolveSafeAddresses(hostname) {
  const clean = hostname.toLowerCase().replace(/^\[|\]$/g, '').replace(/\.$/, '');
  if (FORBIDDEN_HOSTNAMES.has(clean) || clean.endsWith('.localhost') || clean.endsWith('.local') || clean.endsWith('.internal')) {
    throw new SafeFetchError('That host cannot be scanned.', 400);
  }
  const literalFamily = net.isIP(clean);
  if (literalFamily) {
    if (!isPublicIp(clean)) {
      throw new SafeFetchError('Private or local network addresses cannot be scanned.', 400);
    }
    return [{ address: clean, family: literalFamily }];
  }
  let records;
  try {
    records = await dns.promises.lookup(clean, { all: true, verbatim: true });
  } catch {
    throw new SafeFetchError(`Could not resolve host "${clean}".`, 502);
  }
  if (!records || records.length === 0) {
    throw new SafeFetchError(`Could not resolve host "${clean}".`, 502);
  }
  for (const r of records) {
    if (!isPublicIp(r.address)) {
      throw new SafeFetchError('Target resolved to a private or restricted network address.', 400);
    }
  }
  return records;
}

function requestOnce(urlObj, options, safeAddresses) {
  const isHttps = urlObj.protocol === 'https:';
  const transport = isHttps ? https : http;
  const timeoutMs = options.timeoutMs ?? FETCH_TIMEOUT_MS;
  const maxBytes = options.maxBytes ?? MAX_BODY_BYTES;
  const method = options.method || 'GET';

  const lookup = (_host, opts, cb) => {
    if (opts && opts.all) {
      cb(null, safeAddresses);
    } else {
      cb(null, safeAddresses[0].address, safeAddresses[0].family);
    }
  };

  return new Promise((resolve, reject) => {
    const req = transport.request(
      {
        protocol: urlObj.protocol,
        hostname: urlObj.hostname,
        port: urlObj.port || (isHttps ? 443 : 80),
        path: `${urlObj.pathname}${urlObj.search}`,
        method,
        headers: {
          'User-Agent': USER_AGENT,
          Accept: options.accept || 'text/html,application/xhtml+xml,application/json,text/plain;q=0.9,*/*;q=0.5',
          'Accept-Language': 'en-US,en;q=0.8',
          ...(options.headers || {}),
        },
        lookup,
        timeout: timeoutMs,
      },
      (res) => {
        const status = res.statusCode || 0;
        const headers = res.headers;

        if (options.headersOnly) {
          res.on('error', () => {});
          res.resume();
          req.destroy();
          resolve({ status, headers, body: '', finalUrl: urlObj.href });
          return;
        }

        // Redirects handled by caller
        if (status >= 300 && status < 400 && headers.location) {
          res.on('error', () => {});
          res.resume();
          resolve({ status, headers, body: '', finalUrl: urlObj.href, redirected: true });
          return;
        }

        // If caller wants to short-circuit binary files (direct download links)
        const ct = String(headers['content-type'] || '');
        const cd = String(headers['content-disposition'] || '');
        if (options.stopOnBinary && (BINARY_CONTENT_TYPE_RE.test(ct) || /\battachment\b/i.test(cd))) {
          res.on('error', () => {});
          res.destroy();
          resolve({ status, headers, body: '', finalUrl: urlObj.href, isBinary: true });
          return;
        }

        const chunks = [];
        let total = 0;
        let finished = false;

        const done = () => {
          if (finished) return;
          finished = true;
          resolve({
            status,
            headers,
            body: Buffer.concat(chunks).toString('utf8'),
            finalUrl: urlObj.href,
            truncated: total > maxBytes,
          });
        };

        res.on('data', (chunk) => {
          total += chunk.length;
          if (total <= maxBytes) {
            chunks.push(chunk);
          } else {
            res.destroy();
            done();
          }
        });
        res.on('end', done);
        res.on('close', done);
        res.on('error', (err) => {
          if (!finished) {
            finished = true;
            reject(err);
          }
        });
      }
    );

    req.on('timeout', () => {
      req.destroy(new SafeFetchError('The site took too long to respond.', 504));
    });

    req.on('error', (err) => {
      if (err instanceof SafeFetchError) {
        reject(err);
      } else {
        reject(new SafeFetchError('Could not connect to that site.', 502));
      }
    });

    req.end();
  });
}

async function safeFetch(rawUrl, options = {}) {
  let current = normalizeInputUrl(rawUrl);
  for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
    const safeAddresses = await resolveSafeAddresses(current.hostname);
    const res = await requestOnce(current, options, safeAddresses);
    if (res.status >= 300 && res.status < 400 && res.headers.location && hop < MAX_REDIRECTS) {
      let nextUrl;
      try {
        nextUrl = new URL(res.headers.location, current);
      } catch {
        throw new SafeFetchError('Received an invalid redirect URL.', 502);
      }
      current = normalizeInputUrl(nextUrl.href);
      continue;
    }
    return { ...res, finalUrl: current.href };
  }
  throw new SafeFetchError('Too many redirects while loading that site.', 502);
}

function decodeHtmlEntities(str) {
  if (!str) return '';
  return str
    .replace(/&#x([0-9a-fA-F]+);/g, (_, hex) => {
      const code = parseInt(hex, 16);
      return Number.isFinite(code) && code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : '';
    })
    .replace(/&#(\d+);/g, (_, dec) => {
      const code = parseInt(dec, 10);
      return Number.isFinite(code) && code > 0 && code <= 0x10ffff ? String.fromCodePoint(code) : '';
    })
    .replace(/&amp;/gi, '&')
    .replace(/&quot;/gi, '"')
    .replace(/&apos;|&#39;/gi, "'")
    .replace(/&lt;/gi, '<')
    .replace(/&gt;/gi, '>')
    .replace(/&nbsp;/gi, ' ');
}

function stripTags(html) {
  return decodeHtmlEntities(String(html || '').replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim());
}

function safeDecodeComponent(str) {
  try {
    return decodeURIComponent(str);
  } catch {
    return str;
  }
}

function extractFilenameFromUrl(urlStr, contentDisposition = '') {
  if (contentDisposition) {
    const starMatch = contentDisposition.match(/filename\*\s*=\s*(?:UTF-8''|utf-8'')([^;\r\n]+)/i);
    if (starMatch) {
      const name = safeDecodeComponent(starMatch[1].trim().replace(/^"|"$/g, ''));
      if (name) return sanitizeFileName(name);
    }
    const plainMatch = contentDisposition.match(/filename\s*=\s*"?([^";\r\n]+)"?/i);
    if (plainMatch) {
      const name = safeDecodeComponent(plainMatch[1].trim());
      if (name) return sanitizeFileName(name);
    }
  }
  try {
    const u = new URL(urlStr);
    let path = u.pathname;
    // SourceForge direct download wrapper: /projects/app/files/v1/app.exe/download
    if (/sourceforge\.net$/i.test(u.hostname) && path.endsWith('/download')) {
      path = path.slice(0, -'/download'.length);
    }
    const segs = path.split('/').filter(Boolean);
    if (!segs.length) return '';
    return sanitizeFileName(safeDecodeComponent(segs[segs.length - 1]));
  } catch {
    return '';
  }
}

function sanitizeFileName(name) {
  return String(name || '').replace(/[\r\n\t\0]/g, '').trim().slice(0, 220);
}

function detectExtension(filename) {
  const lower = String(filename || '').toLowerCase();
  if (!lower) return null;
  if (CHECKSUM_NAME_RE.test(lower)) {
    return lower.endsWith('.txt') ? lower.slice(0, -4).split('.').pop() || 'sha256' : lower;
  }
  for (const ext of COMPOUND_EXTENSIONS) {
    if (lower.endsWith(`.${ext}`)) return ext;
  }
  const dot = lower.lastIndexOf('.');
  if (dot <= 0 || dot === lower.length - 1) return null;
  const ext = lower.slice(dot + 1);
  if (EXTENSION_META.has(ext)) return ext;
  return null;
}

function inferPlatform(filename, ext, context = '') {
  const meta = EXTENSION_META.get(ext);
  const combined = `${filename} ${context}`.toLowerCase();

  if (meta?.category === 'checksum') return 'Checksum';
  if (meta && ['Windows', 'macOS', 'Linux', 'Android', 'iOS'].includes(meta.platform)) {
    return meta.platform;
  }

  // Refine archives / disk images / scripts by filename hints
  if (/(^|[-_.\s(])(win|win32|win64|windows|mingw|msvc)([-_.\s)]|$)/.test(combined)) return 'Windows';
  if (/(^|[-_.\s(])(mac|macos|osx|darwin|apple-silicon|universal)([-_.\s)]|$)/.test(combined)) return 'macOS';
  if (/(^|[-_.\s(])(linux|ubuntu|debian|fedora|redhat|centos|arch|alpine|musl|gnu|nixos)([-_.\s)]|$)/.test(combined)) return 'Linux';
  if (/(^|[-_.\s(])(android|arm64-v8a|armeabi-v7a)([-_.\s)]|$)/.test(combined)) return 'Android';
  if (/(^|[-_.\s(])(ios|iphone|ipad)([-_.\s)]|$)/.test(combined)) return 'iOS';

  return meta?.platform || 'Archive';
}

function inferArch(filename, context = '') {
  const s = `${filename} ${context}`.toLowerCase();
  if (/universal2?|fat\b/.test(s)) return 'Universal';
  if (/arm64-v8a|aarch64|arm64/.test(s)) return 'ARM64';
  if (/armeabi-v7a|armv7l?|armhf/.test(s)) return 'ARMv7';
  if (/x86_64|amd64|win64|x64|64-?bit|64bit|w64/.test(s)) return 'x64';
  if (/i[3-6]86|win32|ia32|x86(?!_64)|32-?bit|32bit|w32/.test(s)) return 'x86';
  if (/ppc64le|ppc64/.test(s)) return 'PPC64';
  if (/riscv64/.test(s)) return 'RISC-V';
  return null;
}

function buildFileEntry({
  name,
  label,
  url,
  ext,
  size = null,
  sizeLabel = null,
  downloads = null,
  releaseTag = null,
  releaseDate = null,
  isPrerelease = false,
  isSource = false,
}) {
  const meta = EXTENSION_META.get(ext) || { platform: 'Archive', category: 'archive', weight: 50 };
  const isChecksum = meta.category === 'checksum' || CHECKSUM_NAME_RE.test(name);
  const platform = isSource ? 'Archive' : inferPlatform(name, ext, label || '');
  const arch = isSource || isChecksum ? null : inferArch(name, label || '');

  return {
    name,
    label: label && label !== name ? label.slice(0, 120) : '',
    url,
    ext,
    category: isSource ? 'source' : isChecksum ? 'checksum' : meta.category,
    platform,
    arch,
    size: Number.isFinite(size) && size > 0 ? size : null,
    sizeLabel: sizeLabel || null,
    downloads: Number.isFinite(downloads) && downloads >= 0 ? downloads : null,
    releaseTag: releaseTag || null,
    releaseDate: releaseDate || null,
    isPrerelease: Boolean(isPrerelease),
    isSource: Boolean(isSource),
    isChecksum,
    weight: isSource ? 20 : meta.weight,
  };
}

function parseSizeHint(text) {
  const m = String(text || '').match(/\b(\d+(?:\.\d+)?)\s*(B|KB|KiB|MB|MiB|GB|GiB|K|M|G)\b/);
  if (!m) return null;
  const num = parseFloat(m[1]);
  if (!Number.isFinite(num) || num <= 0) return null;
  const unit = m[2].toUpperCase();
  if (unit === 'B') return Math.round(num);
  if (unit === 'K' || unit === 'KB' || unit === 'KIB') return Math.round(num * 1024);
  if (unit === 'M' || unit === 'MB' || unit === 'MIB') return Math.round(num * 1024 * 1024);
  if (unit === 'G' || unit === 'GB' || unit === 'GIB') return Math.round(num * 1024 * 1024 * 1024);
  return null;
}

function parseGitHubUrl(urlObj) {
  const host = urlObj.hostname.toLowerCase();
  if (host !== 'github.com' && host !== 'www.github.com') return null;
  const parts = urlObj.pathname.split('/').filter(Boolean);
  if (parts.length < 2) return null;
  const owner = parts[0];
  const repo = parts[1].replace(/\.git$/i, '');
  if (!owner || !repo || GITHUB_RESERVED.has(owner.toLowerCase())) return null;
  if (!/^[A-Za-z0-9_.-]+$/.test(owner) || !/^[A-Za-z0-9_.-]+$/.test(repo)) return null;

  let requestedTag = null;
  let wantLatest = false;
  if (parts[2] === 'releases') {
    if (parts[3] === 'latest') {
      wantLatest = true;
    } else if (parts[3] === 'tag' && parts[4]) {
      requestedTag = safeDecodeComponent(parts.slice(4).join('/'));
    }
  }
  return { owner, repo, requestedTag, wantLatest };
}

function githubHeaders() {
  const headers = {
    Accept: 'application/vnd.github+json',
    'X-GitHub-Api-Version': '2022-11-28',
  };
  if (process.env.GITHUB_TOKEN) {
    headers.Authorization = `Bearer ${process.env.GITHUB_TOKEN}`;
  }
  return headers;
}

async function scanGitHubRepo(gh, originalUrl) {
  const { owner, repo, requestedTag, wantLatest } = gh;
  const baseRepoUrl = `https://github.com/${owner}/${repo}`;
  const repoApiUrl = `https://api.github.com/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`;

  let repoInfo = null;
  let releasesList = [];
  let apiRateLimited = false;

  // Fetch repo metadata (non-fatal if rate-limited)
  try {
    const metaRes = await safeFetch(repoApiUrl, {
      headers: githubHeaders(),
      accept: 'application/vnd.github+json',
      maxBytes: 512 * 1024,
    });
    if (metaRes.status === 200) {
      repoInfo = JSON.parse(metaRes.body);
    } else if (metaRes.status === 404) {
      throw new SafeFetchError(`GitHub repository "${owner}/${repo}" was not found or is private.`, 404);
    } else if (metaRes.status === 403 || metaRes.status === 429) {
      apiRateLimited = true;
    }
  } catch (err) {
    if (err instanceof SafeFetchError && err.status === 404) throw err;
  }

  // Fetch releases from GitHub API
  if (!apiRateLimited) {
    let releasesApiUrl = `${repoApiUrl}/releases?per_page=10`;
    if (requestedTag) {
      releasesApiUrl = `${repoApiUrl}/releases/tags/${encodeURIComponent(requestedTag)}`;
    } else if (wantLatest) {
      releasesApiUrl = `${repoApiUrl}/releases/latest`;
    }

    try {
      const relRes = await safeFetch(releasesApiUrl, {
        headers: githubHeaders(),
        accept: 'application/vnd.github+json',
        maxBytes: 2 * 1024 * 1024,
      });
      if (relRes.status === 200) {
        const parsed = JSON.parse(relRes.body);
        releasesList = Array.isArray(parsed) ? parsed : [parsed];
      } else if (relRes.status === 403 || relRes.status === 429) {
        apiRateLimited = true;
      } else if (relRes.status === 404 && (requestedTag || wantLatest)) {
        // Fallback to list all releases if /latest or tag wasn't found
        const allRes = await safeFetch(`${repoApiUrl}/releases?per_page=10`, {
          headers: githubHeaders(),
          accept: 'application/vnd.github+json',
          maxBytes: 2 * 1024 * 1024,
        });
        if (allRes.status === 200) {
          const parsed = JSON.parse(allRes.body);
          releasesList = Array.isArray(parsed) ? parsed : [];
        }
      }
    } catch {
      apiRateLimited = true;
    }
  }

  // Fallback to HTML expanded_assets scrape when GitHub API is rate-limited
  if (apiRateLimited || (releasesList.length === 0 && !repoInfo)) {
    const htmlResult = await scrapeGitHubReleasesHtml(owner, repo, requestedTag);
    if (htmlResult.files.length > 0 || htmlResult.releases.length > 0) {
      return htmlResult;
    }
  }

  const files = [];
  const releases = [];

  for (const rel of releasesList) {
    if (!rel || rel.draft) continue;
    const tag = rel.tag_name || rel.name || 'release';
    releases.push({
      tag,
      name: rel.name || tag,
      publishedAt: rel.published_at || rel.created_at || null,
      prerelease: Boolean(rel.prerelease),
      url: isSafeHttpHref(rel.html_url) ? rel.html_url : `${baseRepoUrl}/releases`,
    });

    if (Array.isArray(rel.assets)) {
      for (const asset of rel.assets) {
        if (!asset || !asset.browser_download_url || !isSafeHttpHref(asset.browser_download_url)) continue;
        const name = sanitizeFileName(asset.name || extractFilenameFromUrl(asset.browser_download_url));
        const ext = detectExtension(name) || 'bin';
        files.push(
          buildFileEntry({
            name,
            label: asset.label || '',
            url: asset.browser_download_url,
            ext,
            size: asset.size,
            downloads: asset.download_count,
            releaseTag: tag,
            releaseDate: asset.updated_at || rel.published_at || null,
            isPrerelease: Boolean(rel.prerelease),
            isSource: false,
          })
        );
      }
    }

    // Add source code archives as toggleable source entries
    const safeTagEnc = encodeURIComponent(tag);
    files.push(
      buildFileEntry({
        name: `${repo}-${tag}-source.zip`,
        label: `Source code (zip) · ${tag}`,
        url: `${baseRepoUrl}/archive/refs/tags/${safeTagEnc}.zip`,
        ext: 'zip',
        releaseTag: tag,
        releaseDate: rel.published_at || null,
        isPrerelease: Boolean(rel.prerelease),
        isSource: true,
      })
    );
    files.push(
      buildFileEntry({
        name: `${repo}-${tag}-source.tar.gz`,
        label: `Source code (tar.gz) · ${tag}`,
        url: `${baseRepoUrl}/archive/refs/tags/${safeTagEnc}.tar.gz`,
        ext: 'tar.gz',
        releaseTag: tag,
        releaseDate: rel.published_at || null,
        isPrerelease: Boolean(rel.prerelease),
        isSource: true,
      })
    );
  }

  // If no releases exist, still offer the default branch source archive
  let note = null;
  if (releases.length === 0) {
    const branch = repoInfo?.default_branch || 'main';
    files.push(
      buildFileEntry({
        name: `${repo}-${branch}.zip`,
        label: `Source archive (${branch} branch)`,
        url: `${baseRepoUrl}/archive/refs/heads/${encodeURIComponent(branch)}.zip`,
        ext: 'zip',
        isSource: false,
      })
    );
    files.push(
      buildFileEntry({
        name: `${repo}-${branch}.tar.gz`,
        label: `Source archive (${branch} branch)`,
        url: `${baseRepoUrl}/archive/refs/heads/${encodeURIComponent(branch)}.tar.gz`,
        ext: 'tar.gz',
        isSource: false,
      })
    );
    note = 'No published GitHub Releases were found for this repository, so branch source archives are listed instead.';
  }

  return {
    sourceType: 'github-releases',
    title: repoInfo?.full_name || `${owner}/${repo}`,
    subtitle: repoInfo?.description || (releases.length ? `${releases.length} GitHub release${releases.length === 1 ? '' : 's'} found` : 'GitHub repository'),
    sourceUrl: releases.length && requestedTag ? `${baseRepoUrl}/releases/tag/${encodeURIComponent(requestedTag)}` : `${baseRepoUrl}/releases`,
    inputUrl: originalUrl,
    repo: {
      owner,
      name: repo,
      stars: typeof repoInfo?.stargazers_count === 'number' ? repoInfo.stargazers_count : null,
      description: repoInfo?.description || '',
      htmlUrl: baseRepoUrl,
    },
    releases,
    files: files.slice(0, MAX_FILES),
    note,
  };
}

async function scrapeGitHubReleasesHtml(owner, repo, requestedTag) {
  const baseRepoUrl = `https://github.com/${owner}/${repo}`;
  const targetUrl = requestedTag
    ? `${baseRepoUrl}/releases/tag/${encodeURIComponent(requestedTag)}`
    : `${baseRepoUrl}/releases`;
  const res = await safeFetch(targetUrl);
  const tagMatches = new Set();
  if (requestedTag) tagMatches.add(requestedTag);
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const tagRe = new RegExp(`/${esc(owner)}/${esc(repo)}/releases/tag/([^"'#?\\s]+)`, 'gi');
  let m;
  while ((m = tagRe.exec(res.body)) !== null && tagMatches.size < 5) {
    tagMatches.add(safeDecodeComponent(m[1]));
  }

  const releases = [];
  const files = [];
  const seen = new Set();

  for (const tag of tagMatches) {
    releases.push({
      tag,
      name: tag,
      publishedAt: null,
      prerelease: false,
      url: `${baseRepoUrl}/releases/tag/${encodeURIComponent(tag)}`,
    });
    try {
      const assetsRes = await safeFetch(`${baseRepoUrl}/releases/expanded_assets/${encodeURIComponent(tag)}`);
      if (assetsRes.status !== 200) continue;
      const anchorRe = /<a\b[^>]*href\s*=\s*(?:"([^"]*)"|'([^']*)')[^>]*>([\s\S]*?)<\/a>/gi;
      let am;
      while ((am = anchorRe.exec(assetsRes.body)) !== null) {
        const href = decodeHtmlEntities(am[1] || am[2] || '').trim();
        if (!href) continue;
        let abs;
        try {
          abs = new URL(href, 'https://github.com').href;
        } catch {
          continue;
        }
        if (!isSafeHttpHref(abs) || seen.has(abs)) continue;
        if (!/\/releases\/download\/|\/archive\/refs\//i.test(abs)) continue;
        seen.add(abs);
        const name = extractFilenameFromUrl(abs);
        const ext = detectExtension(name) || 'bin';
        const isSource = /\/archive\/refs\//i.test(abs);
        files.push(
          buildFileEntry({
            name: isSource ? `${repo}-${tag}-source.${ext}` : name,
            label: stripTags(am[3]),
            url: abs,
            ext,
            releaseTag: tag,
            isSource,
          })
        );
      }
    } catch {
      // ignore single tag scrape error
    }
  }

  return {
    sourceType: 'github-releases',
    title: `${owner}/${repo}`,
    subtitle: releases.length ? `${releases.length} GitHub release${releases.length === 1 ? '' : 's'} found` : 'GitHub releases',
    sourceUrl: targetUrl,
    inputUrl: baseRepoUrl,
    repo: { owner, name: repo, stars: null, description: '', htmlUrl: baseRepoUrl },
    releases,
    files: files.slice(0, MAX_FILES),
    note: files.length ? null : 'Could not load release assets from GitHub right now.',
  };
}

function parseGitLabUrl(urlObj) {
  if (urlObj.hostname.toLowerCase() !== 'gitlab.com') return null;
  const cleanPath = urlObj.pathname.replace(/\/-\/.*$/, '').replace(/^\/|\/$/g, '');
  const parts = cleanPath.split('/').filter(Boolean);
  if (parts.length < 2) return null;
  return { projectPath: cleanPath, name: parts[parts.length - 1] };
}

async function scanGitLabRepo(gl, originalUrl) {
  const apiUrl = `https://gitlab.com/api/v4/projects/${encodeURIComponent(gl.projectPath)}/releases?per_page=10`;
  const res = await safeFetch(apiUrl, { accept: 'application/json', maxBytes: 1.5 * 1024 * 1024 });
  if (res.status !== 200) {
    throw new SafeFetchError('Could not read releases for that GitLab project.', res.status === 404 ? 404 : 502);
  }
  const data = JSON.parse(res.body);
  if (!Array.isArray(data)) {
    throw new SafeFetchError('Unexpected response from GitLab.', 502);
  }
  const files = [];
  const releases = [];
  const seen = new Set();
  for (const rel of data) {
    const tag = rel.tag_name || rel.name || 'release';
    releases.push({
      tag,
      name: rel.name || tag,
      publishedAt: rel.released_at || rel.created_at || null,
      prerelease: Boolean(rel.upcoming_release),
      url: isSafeHttpHref(rel._links?.self) ? rel._links.self : `https://gitlab.com/${gl.projectPath}/-/releases`,
    });
    for (const link of rel.assets?.links || []) {
      const url = link.direct_asset_url || link.url;
      if (!url || !isSafeHttpHref(url) || seen.has(url)) continue;
      seen.add(url);
      const name = sanitizeFileName(extractFilenameFromUrl(url) || link.name || 'download');
      const ext = detectExtension(name) || detectExtension(link.name || '') || 'bin';
      files.push(
        buildFileEntry({
          name,
          label: link.name || '',
          url,
          ext,
          releaseTag: tag,
          releaseDate: rel.released_at || null,
          isPrerelease: Boolean(rel.upcoming_release),
        })
      );
    }
    for (const src of rel.assets?.sources || []) {
      if (!src.url || !isSafeHttpHref(src.url) || seen.has(src.url)) continue;
      seen.add(src.url);
      const ext = detectExtension(src.url) || src.format || 'zip';
      files.push(
        buildFileEntry({
          name: `${gl.name}-${tag}-source.${ext}`,
          label: `Source code (${ext}) · ${tag}`,
          url: src.url,
          ext,
          releaseTag: tag,
          releaseDate: rel.released_at || null,
          isSource: true,
        })
      );
    }
  }
  return {
    sourceType: 'gitlab-releases',
    title: gl.projectPath,
    subtitle: `${releases.length} GitLab release${releases.length === 1 ? '' : 's'} found`,
    sourceUrl: `https://gitlab.com/${gl.projectPath}/-/releases`,
    inputUrl: originalUrl,
    repo: { owner: gl.projectPath.split('/')[0], name: gl.name, stars: null, description: '', htmlUrl: `https://gitlab.com/${gl.projectPath}` },
    releases,
    files: files.slice(0, MAX_FILES),
    note: files.length ? null : 'No downloadable release files were found on this GitLab project.',
  };
}

function parseWebPageFiles(html, finalUrl) {
  let baseUrl = finalUrl;
  const baseMatch = html.match(/<base\b[^>]*href\s*=\s*(?:"([^"]+)"|'([^']+)')[^>]*>/i);
  if (baseMatch) {
    const rawBase = decodeHtmlEntities(baseMatch[1] || baseMatch[2] || '').trim();
    try {
      const resolved = new URL(rawBase, finalUrl);
      if (resolved.protocol === 'http:' || resolved.protocol === 'https:') {
        baseUrl = resolved.href;
      }
    } catch {
      // ignore invalid <base>
    }
  }

  const titleMatch = html.match(/<title\b[^>]*>([\s\S]*?)<\/title>/i);
  const title = titleMatch ? stripTags(titleMatch[1]).slice(0, 140) : new URL(finalUrl).hostname;
  const isDirectory = /\bindex of\b/i.test(title) || /<title>\s*index of/i.test(html);

  const byUrl = new Map();

  const registerCandidate = (rawHref, rawLabel, surroundingText = '') => {
    const cleaned = decodeHtmlEntities(rawHref).trim();
    if (!cleaned || cleaned.startsWith('#') || cleaned.startsWith('javascript:') || cleaned.startsWith('mailto:') || cleaned.startsWith('data:')) {
      return;
    }
    let absUrl;
    try {
      absUrl = new URL(cleaned, baseUrl);
    } catch {
      return;
    }
    if (absUrl.protocol !== 'http:' && absUrl.protocol !== 'https:') return;
    absUrl.hash = '';
    const href = absUrl.href;

    const filename = extractFilenameFromUrl(href);
    const ext = detectExtension(filename);
    if (!ext) return;

    const label = stripTags(rawLabel);
    const sizeHint = parseSizeHint(surroundingText);

    const existing = byUrl.get(href);
    if (existing) {
      if (!existing.label && label && label !== filename) existing.label = label.slice(0, 120);
      if (!existing.size && sizeHint) existing.size = sizeHint;
      return;
    }

    byUrl.set(
      href,
      buildFileEntry({
        name: filename,
        label,
        url: href,
        ext,
        size: sizeHint,
      })
    );
  };

  // Parse <a> and <area> tags
  const tagRe = /<(a|area)\b[^>]*href\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))[^>]*>([\s\S]*?)<\/\1>|<(area)\b[^>]*href\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))[^>]*>/gi;
  let m;
  while ((m = tagRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
    const href = m[2] ?? m[3] ?? m[4] ?? m[7] ?? m[8] ?? m[9] ?? '';
    const inner = m[5] || '';
    // Grab nearby text after the closing tag for directory listings showing file size on the same line
    const tail = isDirectory ? stripTags(html.slice(m.index + m[0].length, m.index + m[0].length + 120)) : '';
    registerCandidate(href, inner, tail);
  }

  // Fallback: raw URLs in plain text / markdown / pre blocks
  if (byUrl.size < 40) {
    const rawUrlRe = /https?:\/\/[^\s"'<>)\]]+/gi;
    let rm;
    while ((rm = rawUrlRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
      const candidate = rm[0].replace(/[.,;:]+$/, '');
      if (detectExtension(extractFilenameFromUrl(candidate))) {
        registerCandidate(candidate, '');
      }
    }
  }

  const files = Array.from(byUrl.values()).sort((a, b) => {
    if (a.isChecksum !== b.isChecksum) return a.isChecksum ? 1 : -1;
    if (a.isSource !== b.isSource) return a.isSource ? 1 : -1;
    if (b.weight !== a.weight) return b.weight - a.weight;
    return a.name.localeCompare(b.name);
  });

  const hostname = new URL(finalUrl).hostname.replace(/^www\./i, '');
  return {
    sourceType: isDirectory ? 'directory' : 'webpage',
    title: title || hostname,
    subtitle: isDirectory ? `Directory listing on ${hostname}` : hostname,
    sourceUrl: finalUrl,
    repo: null,
    releases: [],
    files,
    note: files.length
      ? null
      : 'No direct installable file links were found on this page. Sites that load download links with JavaScript or redirect portals may hide file URLs until clicked.',
  };
}

function detectMediaExtension(filename) {
  const lower = String(filename || '').toLowerCase();
  if (!lower) return null;
  const dot = lower.lastIndexOf('.');
  if (dot <= 0 || dot === lower.length - 1) return null;
  const ext = lower.slice(dot + 1);
  if (MEDIA_EXTENSION_META.has(ext)) return ext;
  return null;
}

export function isAllowedDownloadExtension(urlOrName) {
  const name = urlOrName.includes('://') ? extractFilenameFromUrl(urlOrName) : urlOrName;
  return Boolean(detectExtension(name) || detectMediaExtension(name));
}

function buildMediaEntry({ name, label, url, ext, size = null, mediaKind = null }) {
  const meta = MEDIA_EXTENSION_META.get(ext) || {
    platform: mediaKind || 'Images',
    category: mediaKind === 'Video' ? 'video-media' : mediaKind === 'Audio' ? 'audio-media' : 'image-media',
    weight: 60,
  };
  return {
    name,
    label: label && label !== name ? label.slice(0, 120) : '',
    url,
    ext,
    category: meta.category,
    platform: meta.platform,
    arch: null,
    size: Number.isFinite(size) && size > 0 ? size : null,
    sizeLabel: null,
    downloads: null,
    releaseTag: null,
    releaseDate: null,
    isPrerelease: false,
    isSource: false,
    isChecksum: false,
    isMedia: true,
    weight: meta.weight,
  };
}

function pickBestSrcset(srcset) {
  const candidates = String(srcset || '')
    .split(',')
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const bits = part.split(/\s+/);
      const url = bits[0];
      const desc = bits[1] || '';
      const wMatch = desc.match(/^(\d+)w$/i);
      const xMatch = desc.match(/^(\d+(?:\.\d+)?)x$/i);
      const score = wMatch ? Number(wMatch[1]) : xMatch ? Number(xMatch[1]) * 1000 : 1;
      return { url, score };
    })
    .filter((c) => c.url && !c.url.startsWith('data:'));
  if (!candidates.length) return '';
  candidates.sort((a, b) => b.score - a.score);
  return candidates[0].url;
}

function inferMediaKindFromContentType(ct) {
  const lower = String(ct || '').toLowerCase();
  if (lower.startsWith('video/')) return 'Video';
  if (lower.startsWith('audio/')) return 'Audio';
  if (lower.startsWith('image/')) return 'Images';
  return null;
}

function inferExtFromMediaContentType(ct) {
  const lower = String(ct || '').toLowerCase().split(';')[0].trim();
  const map = {
    'image/jpeg': 'jpg',
    'image/png': 'png',
    'image/webp': 'webp',
    'image/avif': 'avif',
    'image/gif': 'gif',
    'image/svg+xml': 'svg',
    'image/bmp': 'bmp',
    'image/tiff': 'tiff',
    'image/x-icon': 'ico',
    'video/mp4': 'mp4',
    'video/webm': 'webm',
    'video/quicktime': 'mov',
    'video/ogg': 'ogv',
    'video/x-matroska': 'mkv',
    'audio/mpeg': 'mp3',
    'audio/mp3': 'mp3',
    'audio/wav': 'wav',
    'audio/x-wav': 'wav',
    'audio/flac': 'flac',
    'audio/ogg': 'ogg',
    'audio/opus': 'opus',
    'audio/mp4': 'm4a',
    'audio/aac': 'aac',
  };
  return map[lower] || null;
}

function parseWebPageMedia(html, finalUrl) {
  let baseUrl = finalUrl;
  const baseMatch = html.match(/<base\b[^>]*href\s*=\s*(?:"([^"]+)"|'([^']+)')[^>]*>/i);
  if (baseMatch) {
    const rawBase = decodeHtmlEntities(baseMatch[1] || baseMatch[2] || '').trim();
    try {
      const resolved = new URL(rawBase, finalUrl);
      if (resolved.protocol === 'http:' || resolved.protocol === 'https:') {
        baseUrl = resolved.href;
      }
    } catch {
      // ignore invalid <base>
    }
  }

  const titleMatch = html.match(/<title\b[^>]*>([\s\S]*?)<\/title>/i);
  const title = titleMatch ? stripTags(titleMatch[1]).slice(0, 140) : new URL(finalUrl).hostname;
  const byUrl = new Map();

  const registerMedia = (rawSrc, label = '', fallbackKind = null, sizeHint = null) => {
    const cleaned = decodeHtmlEntities(rawSrc).trim();
    if (!cleaned || cleaned.startsWith('data:') || cleaned.startsWith('blob:') || cleaned.startsWith('#') || cleaned.startsWith('javascript:')) {
      return;
    }
    let absUrl;
    try {
      absUrl = new URL(cleaned, baseUrl);
    } catch {
      return;
    }
    if (absUrl.protocol !== 'http:' && absUrl.protocol !== 'https:') return;
    absUrl.hash = '';
    const href = absUrl.href;

    const rawName = extractFilenameFromUrl(href);
    if (TRACKING_PIXEL_RE.test(rawName)) return;

    let ext = detectMediaExtension(rawName);
    if (!ext && fallbackKind) {
      ext = fallbackKind === 'Video' ? 'mp4' : fallbackKind === 'Audio' ? 'mp3' : 'jpg';
    }
    if (!ext) return;

    const cleanLabel = stripTags(label);
    const existing = byUrl.get(href);
    if (existing) {
      if (!existing.label && cleanLabel && cleanLabel !== rawName) existing.label = cleanLabel.slice(0, 120);
      if (!existing.size && sizeHint) existing.size = sizeHint;
      return;
    }

    const name = rawName && detectMediaExtension(rawName) ? rawName : `${rawName || 'media'}.${ext}`;
    byUrl.set(
      href,
      buildMediaEntry({
        name,
        label: cleanLabel,
        url: href,
        ext,
        size: sizeHint,
        mediaKind: fallbackKind,
      })
    );
  };

  // Extract attribute helper
  const getAttr = (attrs, name) => {
    const re = new RegExp(`\\b${name}\\s*=\\s*(?:"([^"]*)"|'([^']*)'|([^\\s>"']+))`, 'i');
    const match = attrs.match(re);
    return match ? (match[1] ?? match[2] ?? match[3] ?? '') : '';
  };

  // 1. <img> tags (prefer highest-res srcset when present)
  const imgRe = /<img\b([^>]*)>/gi;
  let m;
  while ((m = imgRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
    const attrs = m[1];
    const alt = getAttr(attrs, 'alt');
    const srcset = getAttr(attrs, 'srcset') || getAttr(attrs, 'data-srcset');
    const bestSrcset = srcset ? pickBestSrcset(srcset) : '';
    const src = bestSrcset || getAttr(attrs, 'data-src') || getAttr(attrs, 'data-lazy-src') || getAttr(attrs, 'data-original') || getAttr(attrs, 'src');
    if (src) registerMedia(src, alt, 'Images');
  }

  // 2. <video>, <audio>, <source> tags
  const mediaTagRe = /<(video|audio|source)\b([^>]*)>/gi;
  while ((m = mediaTagRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
    const tag = m[1].toLowerCase();
    const attrs = m[2];
    const type = getAttr(attrs, 'type').toLowerCase();
    const kind = tag === 'video' || type.startsWith('video/')
      ? 'Video'
      : tag === 'audio' || type.startsWith('audio/')
        ? 'Audio'
        : tag === 'source'
          ? 'Images'
          : null;
    const srcset = getAttr(attrs, 'srcset');
    const src = (srcset ? pickBestSrcset(srcset) : '') || getAttr(attrs, 'src') || getAttr(attrs, 'data-src');
    const poster = getAttr(attrs, 'poster');
    if (src && kind) registerMedia(src, getAttr(attrs, 'title') || getAttr(attrs, 'aria-label'), kind);
    if (poster) registerMedia(poster, 'Video poster', 'Images');
  }

  // 3. OpenGraph / Twitter image/video/audio meta tags
  const metaRe = /<meta\b([^>]*)>/gi;
  while ((m = metaRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
    const attrs = m[1];
    const prop = (getAttr(attrs, 'property') || getAttr(attrs, 'name')).toLowerCase();
    const content = getAttr(attrs, 'content');
    if (!content) continue;
    if (prop === 'og:image' || prop === 'og:image:url' || prop === 'twitter:image') {
      registerMedia(content, 'Preview image', 'Images');
    } else if (prop === 'og:video' || prop === 'og:video:url') {
      registerMedia(content, 'Preview video', 'Video');
    } else if (prop === 'og:audio' || prop === 'og:audio:url') {
      registerMedia(content, 'Preview audio', 'Audio');
    }
  }

  // 4. Direct media <a href> links (great for open directories & sound/video pages)
  const isDirectory = /\bindex of\b/i.test(title);
  const anchorRe = /<a\b[^>]*href\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))[^>]*>([\s\S]*?)<\/a>/gi;
  while ((m = anchorRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
    const href = m[1] ?? m[2] ?? m[3] ?? '';
    const ext = detectMediaExtension(extractFilenameFromUrl(decodeHtmlEntities(href)));
    if (!ext) continue;
    const tail = isDirectory ? stripTags(html.slice(m.index + m[0].length, m.index + m[0].length + 120)) : '';
    registerMedia(href, m[4] || '', null, parseSizeHint(tail));
  }

  // 5. Raw URLs in text/markdown
  if (byUrl.size < 40) {
    const rawUrlRe = /https?:\/\/[^\s"'<>)\]]+/gi;
    let rm;
    while ((rm = rawUrlRe.exec(html)) !== null && byUrl.size < MAX_FILES) {
      const candidate = rm[0].replace(/[.,;:]+$/, '');
      if (detectMediaExtension(extractFilenameFromUrl(candidate))) {
        registerMedia(candidate);
      }
    }
  }

  const files = Array.from(byUrl.values()).sort((a, b) => {
    if (b.weight !== a.weight) return b.weight - a.weight;
    return a.name.localeCompare(b.name);
  });

  const hostname = new URL(finalUrl).hostname.replace(/^www\./i, '');
  return {
    sourceType: isDirectory ? 'directory' : 'webpage',
    mode: 'media',
    title: title || hostname,
    subtitle: isDirectory ? `Directory media on ${hostname}` : hostname,
    sourceUrl: finalUrl,
    repo: null,
    releases: [],
    files,
    note: files.length
      ? null
      : 'No direct image, audio, or video files were found on this page. Sites that load media dynamically with JavaScript may not expose direct URLs.',
  };
}

export async function safeFetchBuffer(rawUrl, options = {}) {
  const maxBytes = options.maxBytes ?? 25 * 1024 * 1024;
  const timeoutMs = options.timeoutMs ?? 8000;
  let current = normalizeInputUrl(rawUrl);

  for (let hop = 0; hop <= MAX_REDIRECTS; hop++) {
    const safeAddresses = await resolveSafeAddresses(current.hostname);
    const isHttps = current.protocol === 'https:';
    const transport = isHttps ? https : http;

    const result = await new Promise((resolve, reject) => {
      const req = transport.request(
        {
          protocol: current.protocol,
          hostname: current.hostname,
          port: current.port || (isHttps ? 443 : 80),
          path: `${current.pathname}${current.search}`,
          method: 'GET',
          headers: {
            'User-Agent': USER_AGENT,
            Accept: '*/*',
          },
          lookup: (_host, opts, cb) => {
            if (opts && opts.all) cb(null, safeAddresses);
            else cb(null, safeAddresses[0].address, safeAddresses[0].family);
          },
          timeout: timeoutMs,
        },
        (res) => {
          const status = res.statusCode || 0;
          if (status >= 300 && status < 400 && res.headers.location) {
            res.on('error', () => {});
            res.resume();
            resolve({ redirect: res.headers.location });
            return;
          }
          if (status >= 400 || status < 200) {
            res.on('error', () => {});
            res.resume();
            reject(new SafeFetchError(`HTTP ${status}`, 502));
            return;
          }
          const cl = Number(res.headers['content-length'] || 0);
          if (cl > maxBytes) {
            res.on('error', () => {});
            res.destroy();
            reject(new SafeFetchError('File exceeds maximum bundle size.', 413));
            return;
          }
          const ct = String(res.headers['content-type'] || '').toLowerCase();
          if (ct.startsWith('text/html')) {
            res.on('error', () => {});
            res.destroy();
            reject(new SafeFetchError('URL returned a webpage instead of a file.', 415));
            return;
          }
          const chunks = [];
          let total = 0;
          let failed = false;
          res.on('data', (chunk) => {
            total += chunk.length;
            if (total > maxBytes) {
              failed = true;
              res.destroy();
              reject(new SafeFetchError('File exceeds maximum bundle size.', 413));
              return;
            }
            chunks.push(chunk);
          });
          res.on('end', () => {
            if (failed) return;
            resolve({
              data: Buffer.concat(chunks),
              contentType: ct.split(';')[0].trim(),
              contentDisposition: String(res.headers['content-disposition'] || ''),
              finalUrl: current.href,
            });
          });
          res.on('error', () => {
            if (!failed) {
              failed = true;
              reject(new SafeFetchError('Stream error while downloading file.', 502));
            }
          });
        }
      );

      req.on('timeout', () => {
        req.destroy(new SafeFetchError('File download timed out.', 504));
      });
      req.on('error', (err) => {
        if (err instanceof SafeFetchError) reject(err);
        else reject(new SafeFetchError('Could not connect to download host.', 502));
      });
      req.end();
    });

    if (result.redirect && hop < MAX_REDIRECTS) {
      let nextUrl;
      try {
        nextUrl = new URL(result.redirect, current);
      } catch {
        throw new SafeFetchError('Invalid redirect while fetching file.', 502);
      }
      current = normalizeInputUrl(nextUrl.href);
      continue;
    }
    if (result.redirect) {
      throw new SafeFetchError('Too many redirects while fetching file.', 502);
    }
    return result;
  }
  throw new SafeFetchError('Too many redirects while fetching file.', 502);
}

export async function scanTargetUrl(rawUrl, mode = 'files') {
  const cleanMode = mode === 'media' ? 'media' : 'files';
  const urlObj = normalizeInputUrl(rawUrl);

  // Smart GitHub / GitLab API handlers apply to installable files mode
  if (cleanMode === 'files') {
    const gh = parseGitHubUrl(urlObj);
    if (gh) {
      const ghRes = await scanGitHubRepo(gh, urlObj.href);
      return { ...ghRes, mode: 'files' };
    }

    const gl = parseGitLabUrl(urlObj);
    if (gl) {
      const glRes = await scanGitLabRepo(gl, urlObj.href);
      return { ...glRes, mode: 'files' };
    }
  }

  // General fetch (stops early if the URL itself is a binary file/media)
  const res = await safeFetch(urlObj.href, { stopOnBinary: true });

  if (res.status >= 400) {
    if (res.status === 403 || res.status === 401) {
      throw new SafeFetchError(`That website blocked automated access (HTTP ${res.status}).`, 502);
    }
    if (res.status === 404) {
      throw new SafeFetchError('That page was not found (HTTP 404).', 404);
    }
    throw new SafeFetchError(`That website returned HTTP ${res.status}.`, 502);
  }

  const contentType = String(res.headers['content-type'] || '');
  const contentDisposition = String(res.headers['content-disposition'] || '');
  const contentLengthHeader = res.headers['content-length'];
  const contentLength = contentLengthHeader ? Number(contentLengthHeader) : null;

  // Handle direct media or file link
  const directName = extractFilenameFromUrl(res.finalUrl, contentDisposition);
  const directMediaExt = detectMediaExtension(directName) || inferExtFromMediaContentType(contentType);
  const directFileExt = detectExtension(directName);

  if (cleanMode === 'media' && (directMediaExt || inferMediaKindFromContentType(contentType))) {
    const ext = directMediaExt || 'bin';
    const media = buildMediaEntry({
      name: directName || `media.${ext}`,
      label: '',
      url: res.finalUrl,
      ext,
      size: Number.isFinite(contentLength) && contentLength > 0 ? contentLength : null,
      mediaKind: inferMediaKindFromContentType(contentType),
    });
    return {
      sourceType: 'direct-file',
      mode: 'media',
      title: media.name,
      subtitle: new URL(res.finalUrl).hostname.replace(/^www\./i, ''),
      sourceUrl: res.finalUrl,
      inputUrl: urlObj.href,
      repo: null,
      releases: [],
      files: [media],
      note: 'This link points directly to a media file.',
    };
  }

  if (res.isBinary || (directFileExt && !/text\/html/i.test(contentType))) {
    const ext = directFileExt || directMediaExt || 'bin';
    const file = buildFileEntry({
      name: directName || `download.${ext}`,
      label: '',
      url: res.finalUrl,
      ext,
      size: Number.isFinite(contentLength) && contentLength > 0 ? contentLength : null,
    });
    return {
      sourceType: 'direct-file',
      mode: cleanMode,
      title: file.name,
      subtitle: new URL(res.finalUrl).hostname.replace(/^www\./i, ''),
      sourceUrl: res.finalUrl,
      inputUrl: urlObj.href,
      repo: null,
      releases: [],
      files: [file],
      note: 'This link points directly to a downloadable file.',
    };
  }

  if (cleanMode === 'media') {
    const mediaResult = parseWebPageMedia(res.body, res.finalUrl);
    return { ...mediaResult, inputUrl: urlObj.href };
  }

  const result = parseWebPageFiles(res.body, res.finalUrl);
  return {
    ...result,
    mode: 'files',
    inputUrl: urlObj.href,
  };
}

export async function probeFileSizes(urls) {
  if (!Array.isArray(urls)) {
    throw new SafeFetchError('Expected a list of URLs to inspect.', 400);
  }
  const unique = [];
  const seen = new Set();
  for (const item of urls) {
    if (typeof item !== 'string' || seen.has(item)) continue;
    try {
      const normalized = normalizeInputUrl(item).href;
      if (!seen.has(normalized)) {
        seen.add(normalized);
        unique.push(normalized);
      }
    } catch {
      // skip invalid URLs silently
    }
    if (unique.length >= MAX_PROBE_URLS) break;
  }

  const sizes = {};
  const concurrency = 4;
  let index = 0;

  async function worker() {
    while (index < unique.length) {
      const url = unique[index++];
      try {
        let res = await safeFetch(url, {
          method: 'HEAD',
          headersOnly: true,
          timeoutMs: PROBE_TIMEOUT_MS,
          accept: '*/*',
        });
        if (res.status === 405 || res.status === 403 || res.status === 501) {
          res = await safeFetch(url, {
            method: 'GET',
            headersOnly: true,
            timeoutMs: PROBE_TIMEOUT_MS,
            accept: '*/*',
            headers: { Range: 'bytes=0-0' },
          });
        }
        if (res.status >= 200 && res.status < 400) {
          let bytes = null;
          const cr = String(res.headers['content-range'] || '');
          const crMatch = cr.match(/\/(\d+)\s*$/);
          if (crMatch) {
            bytes = Number(crMatch[1]);
          } else if (res.headers['content-length']) {
            bytes = Number(res.headers['content-length']);
          }
          sizes[url] = {
            size: Number.isFinite(bytes) && bytes > 0 ? bytes : null,
            contentType: res.headers['content-type'] ? String(res.headers['content-type']).split(';')[0].trim() : null,
          };
        }
      } catch {
        // leave unprobed
      }
    }
  }

  await Promise.all(Array.from({ length: Math.min(concurrency, unique.length) }, worker));
  return { sizes };
}
