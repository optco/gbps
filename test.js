/* gbps.me Speed Test Engine — Adaptive, Abort-Safe, Aggregate Throughput */
(function () {
  'use strict';

  const MAX_SPEED = 2000; // Mbps (2 Gbps log scale; numeric readout is uncapped)
  const DOWN_URL  = 'https://speed.cloudflare.com/__down';
  const UP_URLS   = ['https://speed.cloudflare.com/__up', 'https://api.gbps.me'];

  const gaugeArc   = document.getElementById('gaugeArc');
  const needle     = document.getElementById('needle');
  const liveSpeed  = document.getElementById('liveSpeed');
  const liveGbps   = document.getElementById('liveGbps');
  const speedLabel = document.getElementById('speedLabel');
  const startBtn   = document.getElementById('startBtn');
  const logPanel   = document.getElementById('logPanel');

  // Compute true SVG semicircle length (M 30,170 A 130,130 -> ~408.4, not 471)
  const ARC_LEN = (gaugeArc && typeof gaugeArc.getTotalLength === 'function')
    ? gaugeArc.getTotalLength()
    : Math.PI * 130;

  if (gaugeArc) {
    gaugeArc.style.strokeDasharray  = String(ARC_LEN);
    gaugeArc.style.strokeDashoffset = String(ARC_LEN);
  }

  let activeRun = null;

  function speedToPercent(mbps) {
    if (mbps <= 0) return 0;
    return Math.min(1, Math.log10(mbps + 1) / Math.log10(MAX_SPEED + 1));
  }

  function formatSpeed(mbps) {
    if (!isFinite(mbps) || mbps < 0) return '0.0';
    if (mbps < 10) return mbps.toFixed(1);
    if (mbps < 100) return mbps.toFixed(1);
    return String(Math.round(mbps));
  }

  function mbpsToGbps(m) {
    return (Math.max(0, m) / 1000).toFixed(3);
  }

  function getSpeedRating(mbps) {
    if (mbps < 10) return {
      label: 'SLOW', color: '#FF8B94',
      desc: 'Basic browsing & email only.',
      fullDesc: 'Frequent buffering on HD video; best suited for messaging, email, and single-device browsing.'
    };
    if (mbps < 25) return {
      label: 'FAIR', color: '#FFD166',
      desc: 'HD video for 1 device.',
      fullDesc: 'Handles standard HD streaming and browsing, though 4K or simultaneous devices may buffer.'
    };
    if (mbps < 100) return {
      label: 'GOOD', color: '#FDE68A',
      desc: 'HD streaming, 1–3 devices.',
      fullDesc: 'Comfortably handles HD video calls, streaming, and light gaming for 1 to 3 people.'
    };
    if (mbps < 300) return {
      label: 'FAST', color: '#7CCBFF',
      desc: '4K streaming, multi-device.',
      fullDesc: 'Strong modern bandwidth for 4K streaming, large downloads, and multiple devices.'
    };
    return {
      label: 'ULTRA', color: '#5EEAD4',
      desc: 'Multi-4K & low-latency ready.',
      fullDesc: 'Plenty of headroom for multi-4K streaming, cloud backups, and heavy downloads simultaneously.'
    };
  }

  // Draw ticks dynamically against true MAX_SPEED
  (function drawTicks() {
    const g = document.getElementById('ticks');
    if (!g) return;
    g.innerHTML = '';
    const cx = 160, cy = 170, r = 130;
    const labels = [0, 10, 50, 100, 250, 500, 1000, 2000];
    const ns = 'http://www.w3.org/2000/svg';
    labels.forEach((v) => {
      const pct = speedToPercent(v);
      const ang = 180 - pct * 180;
      const rad = ang * Math.PI / 180;
      const x1 = cx + (r - 13) * Math.cos(rad), y1 = cy - (r - 13) * Math.sin(rad);
      const x2 = cx + (r + 2)  * Math.cos(rad), y2 = cy - (r + 2)  * Math.sin(rad);
      const lx = cx + (r - 27) * Math.cos(rad), ly = cy - (r - 27) * Math.sin(rad);

      const line = document.createElementNS(ns, 'line');
      line.setAttribute('class', 'gauge-tick');
      line.setAttribute('x1', x1.toFixed(1));
      line.setAttribute('y1', y1.toFixed(1));
      line.setAttribute('x2', x2.toFixed(1));
      line.setAttribute('y2', y2.toFixed(1));
      g.appendChild(line);

      const text = document.createElementNS(ns, 'text');
      text.setAttribute('class', 'gauge-tick-label');
      text.setAttribute('x', lx.toFixed(1));
      text.setAttribute('y', (ly + 3).toFixed(1));
      text.setAttribute('text-anchor', 'middle');
      text.textContent = v >= 1000 ? `${v / 1000}G` : String(v);
      g.appendChild(text);
    });
  })();

  function setGauge(mbps, isUpload) {
    const pct = speedToPercent(mbps);
    gaugeArc.style.strokeDashoffset = String(ARC_LEN - pct * ARC_LEN);
    const ang = -90 + pct * 180;
    needle.setAttribute('transform', `rotate(${ang.toFixed(2)}, 160, 170)`);

    let col = isUpload ? '#FFD166' : '#38BDF8';
    if (!isUpload && mbps > 750) col = '#5EEAD4';
    else if (!isUpload && mbps > 300) col = '#7CCBFF';
    gaugeArc.style.stroke = col;
    gaugeArc.style.filter = `drop-shadow(0 0 8px ${col}99)`;

    liveSpeed.textContent = mbps < 10 ? mbps.toFixed(1) : String(Math.round(mbps));
    liveGbps.textContent  = mbpsToGbps(mbps);
  }

  function log(msg, type = '') {
    const ts = new Date().toTimeString().split(' ')[0];
    const row = document.createElement('div');
    row.className = 'log-entry' + (type ? ' ' + type : '');
    const tsEl = document.createElement('span');
    tsEl.className = 'log-ts';
    tsEl.textContent = ts;
    const msgEl = document.createElement('span');
    msgEl.className = 'log-msg';
    msgEl.textContent = msg;
    row.appendChild(tsEl);
    row.appendChild(msgEl);
    logPanel.appendChild(row);
    logPanel.scrollTop = logPanel.scrollHeight;
  }

  function setPhase(p) {
    ['ping', 'dl', 'ul', 'done'].forEach((k) => {
      const el = document.getElementById(`phase-${k}`);
      if (el) el.className = 'phase-item';
    });
    if (p) {
      const active = document.getElementById(`phase-${p}`);
      if (active) active.classList.add('active');
    }
  }

  function markDone(p) {
    const el = document.getElementById(`phase-${p}`);
    if (!el) return;
    el.classList.remove('active');
    el.classList.add('done');
  }

  function sleep(ms, signal) {
    return new Promise((resolve) => {
      if (signal && signal.aborted) return resolve();
      const id = setTimeout(resolve, ms);
      if (signal) {
        signal.addEventListener('abort', () => { clearTimeout(id); resolve(); }, { once: true });
      }
    });
  }

  function animateValue(el, target, dur = 650) {
    const from = parseFloat(el.textContent) || 0;
    const t0 = performance.now();
    const isSmall = target < 10;
    function frame(now) {
      const p = Math.min((now - t0) / dur, 1);
      const ease = 1 - Math.pow(1 - p, 3);
      const v = from + (target - from) * ease;
      el.textContent = isSmall ? v.toFixed(1) : String(Math.round(v));
      el.classList.add('animated-val');
      if (p < 1) requestAnimationFrame(frame);
      else el.textContent = isSmall ? target.toFixed(1) : String(Math.round(target));
    }
    requestAnimationFrame(frame);
  }

  function percentile(arr, p) {
    if (!arr.length) return 0;
    const sorted = [...arr].sort((a, b) => a - b);
    const idx = (sorted.length - 1) * p;
    const lo = Math.floor(idx), hi = Math.ceil(idx);
    if (lo === hi) return sorted[lo];
    return sorted[lo] + (sorted[hi] - sorted[lo]) * (idx - lo);
  }

  function meanAbsJitter(samples) {
    if (samples.length < 2) return 0;
    let sum = 0;
    for (let i = 1; i < samples.length; i++) {
      sum += Math.abs(samples[i] - samples[i - 1]);
    }
    return sum / (samples.length - 1);
  }

  function formatProtocol(raw) {
    if (!raw) return 'HTTPS';
    const v = raw.toLowerCase();
    if (v === 'h3' || v.startsWith('h3-')) return 'HTTP/3';
    if (v === 'h2') return 'HTTP/2';
    if (v === 'http/1.1') return 'HTTP/1.1';
    return raw.toUpperCase();
  }

  function makeIncompressibleBuffer(bytes) {
    const buf = new Uint8Array(bytes);
    const step = 65536;
    const seed = new Uint8Array(step);
    if (window.crypto && typeof window.crypto.getRandomValues === 'function') {
      window.crypto.getRandomValues(seed);
    } else {
      for (let i = 0; i < step; i++) seed[i] = (i * 131 + 17) & 0xff;
    }
    for (let offset = 0; offset < bytes; offset += step) {
      const len = Math.min(step, bytes - offset);
      buf.set(len === step ? seed : seed.subarray(0, len), offset);
    }
    return buf;
  }

  function trackAbortableXhr(ctx, xhr) {
    ctx.xhrs.add(xhr);
    const cleanup = () => ctx.xhrs.delete(xhr);
    xhr.addEventListener('loadend', cleanup, { once: true });
    return cleanup;
  }

  const COLO_MAP = {
    JNB: 'Johannesburg', CPT: 'Cape Town', DUR: 'Durban', NBO: 'Nairobi', CAI: 'Cairo', LOS: 'Lagos',
    LHR: 'London', MAN: 'Manchester', DUB: 'Dublin', FRA: 'Frankfurt', MUC: 'Munich', BER: 'Berlin',
    AMS: 'Amsterdam', CDG: 'Paris', MRS: 'Marseille', BRU: 'Brussels', MAD: 'Madrid', BCN: 'Barcelona',
    MXP: 'Milan', FCO: 'Rome', ZRH: 'Zurich', VIE: 'Vienna', WAW: 'Warsaw', ARN: 'Stockholm',
    CPH: 'Copenhagen', OSL: 'Oslo', HEL: 'Helsinki', LIS: 'Lisbon', ATH: 'Athens', IST: 'Istanbul',
    DXB: 'Dubai', DOH: 'Doha', RUH: 'Riyadh', TLV: 'Tel Aviv',
    KHI: 'Karachi', LHE: 'Lahore', ISB: 'Islamabad', BOM: 'Mumbai', DEL: 'New Delhi', BLR: 'Bengaluru',
    MAA: 'Chennai', HYD: 'Hyderabad', CCU: 'Kolkata', SIN: 'Singapore', KUL: 'Kuala Lumpur',
    BKK: 'Bangkok', HKG: 'Hong Kong', TPE: 'Taipei', NRT: 'Tokyo', KIX: 'Osaka', ICN: 'Seoul',
    SYD: 'Sydney', MEL: 'Melbourne', BNE: 'Brisbane', PER: 'Perth', AKL: 'Auckland',
    EWR: 'Newark', JFK: 'New York', IAD: 'Ashburn', BOS: 'Boston', PHL: 'Philadelphia',
    MIA: 'Miami', ATL: 'Atlanta', ORD: 'Chicago', DFW: 'Dallas', IAH: 'Houston', DEN: 'Denver',
    PHX: 'Phoenix', LAX: 'Los Angeles', SFO: 'San Francisco', SJC: 'San Jose', SEA: 'Seattle',
    YYZ: 'Toronto', YVR: 'Vancouver', YUL: 'Montreal', GRU: 'São Paulo', GIG: 'Rio de Janeiro',
    EZE: 'Buenos Aires', SCL: 'Santiago', BOG: 'Bogotá', MEX: 'Mexico City'
  };

  function formatServerLabel(colo) {
    if (!colo) return { main: 'Cloudflare Edge', sub: 'Anycast CDN' };
    const code = colo.toUpperCase();
    const city = COLO_MAP[code];
    return {
      main: city ? `${city} (${code})` : `Cloudflare (${code})`,
      sub: `Cloudflare Edge · ${code}`
    };
  }

  function applyClientServerUi(meta) {
    const clientEl = document.getElementById('info-client');
    const clientSub = document.getElementById('info-client-sub');
    const serverEl = document.getElementById('info-server');
    const serverSub = document.getElementById('info-server-sub');
    const protoEl = document.getElementById('info-proto');

    if (clientEl && clientSub) {
      const locParts = [meta.clientCity, meta.clientCountry].filter(Boolean);
      if (locParts.length) {
        clientEl.textContent = locParts.join(', ');
        const subParts = [];
        if (meta.asn) subParts.push(`AS${meta.asn}`);
        if (meta.ip) subParts.push(meta.ip);
        clientSub.textContent = subParts.length ? subParts.join(' · ') : 'Public Client';
      } else if (meta.ip) {
        clientEl.textContent = meta.ip;
        clientSub.textContent = meta.asn ? `AS${meta.asn}` : 'Client IP';
      } else {
        clientEl.textContent = 'Unavailable';
        clientSub.textContent = '—';
      }
      clientEl.title = meta.ip ? `${clientEl.textContent} (${meta.ip})` : clientEl.textContent;
      clientSub.title = clientSub.textContent;
    }

    if (serverEl && serverSub) {
      const srv = formatServerLabel(meta.colo);
      serverEl.textContent = srv.main;
      serverSub.textContent = srv.sub;
      serverEl.title = srv.main;
    }

    if (protoEl && meta.proto) {
      protoEl.textContent = formatProtocol(meta.proto);
    }
  }

  async function timedProbe(signal, timeoutMs = 4000) {
    const url = `${DOWN_URL}?bytes=0&_=${Date.now().toString(36)}${Math.random().toString(36).slice(2, 7)}`;
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    const onAbort = () => ctrl.abort();
    if (signal) signal.addEventListener('abort', onAbort, { once: true });

    const t0 = performance.now();
    try {
      const res = await fetch(url, { cache: 'no-store', mode: 'cors', signal: ctrl.signal });
      const rtt = performance.now() - t0;
      if (!res.ok) throw new Error(`HTTP ${res.status}`);

      let proto = '';
      try {
        const entries = performance.getEntriesByName(url);
        if (entries && entries.length) proto = entries[entries.length - 1].nextHopProtocol || '';
      } catch (_) {}

      return {
        ok: true,
        rtt,
        colo: res.headers.get('cf-meta-colo') || '',
        clientCity: res.headers.get('cf-meta-city') || '',
        clientCountry: res.headers.get('cf-meta-country') || '',
        asn: res.headers.get('cf-meta-asn') || '',
        ip: res.headers.get('cf-meta-ip') || '',
        proto
      };
    } catch (err) {
      return { ok: false, aborted: !!(signal && signal.aborted) };
    } finally {
      clearTimeout(timer);
      if (signal) signal.removeEventListener('abort', onAbort);
    }
  }

  async function fetchColoFromUp(signal) {
    try {
      const res = await fetch(`${UP_URLS[0]}?_=${Date.now().toString(36)}`, {
        method: 'POST',
        body: new Blob([''], { type: 'text/plain' }),
        cache: 'no-store',
        mode: 'cors',
        signal
      });
      return res.headers.get('cf-meta-colo') || '';
    } catch (_) {
      return '';
    }
  }

  let lastMeta = { colo: '', clientCity: '', clientCountry: '', asn: '', ip: '', proto: '' };

  async function detectEndpoints(signal) {
    const probe = await timedProbe(signal, 4500);
    if (probe.ok) {
      lastMeta = {
        colo: probe.colo || lastMeta.colo,
        clientCity: probe.clientCity || lastMeta.clientCity,
        clientCountry: probe.clientCountry || lastMeta.clientCountry,
        asn: probe.asn || lastMeta.asn,
        ip: probe.ip || lastMeta.ip,
        proto: probe.proto || lastMeta.proto
      };
    }
    if (!lastMeta.colo && !(signal && signal.aborted)) {
      const upColo = await fetchColoFromUp(signal);
      if (upColo) lastMeta.colo = upColo;
    }
    applyClientServerUi(lastMeta);
    return lastMeta;
  }

  // Auto-detect client & server immediately on page load
  detectEndpoints();

  function startLoadedLatencySampler(ctx) {
    const rtts = [];
    let stopped = false;
    let inFlight = false;

    const timer = setInterval(async () => {
      if (stopped || inFlight || ctx.signal.aborted) return;
      inFlight = true;
      const p = await timedProbe(ctx.signal, 3000);
      inFlight = false;
      if (!stopped && p.ok) rtts.push(p.rtt);
    }, 850);

    return () => {
      stopped = true;
      clearInterval(timer);
      if (!rtts.length) return null;
      return Math.round(percentile(rtts, 0.5));
    };
  }

  // ── 1. Warm-up + Endpoint Discovery + Idle Latency/Jitter/Loss ──
  async function measurePing(ctx) {
    setPhase('ping');
    speedLabel.textContent = 'MEASURING LATENCY';
    log('Warming up connection to edge server...', 'info');

    // 2 warm-up requests excluded from stats (DNS + TCP + TLS handshake)
    for (let w = 0; w < 2; w++) {
      if (ctx.signal.aborted) return null;
      const warm = await timedProbe(ctx.signal, 4500);
      if (warm.ok) {
        lastMeta = {
          colo: warm.colo || lastMeta.colo,
          clientCity: warm.clientCity || lastMeta.clientCity,
          clientCountry: warm.clientCountry || lastMeta.clientCountry,
          asn: warm.asn || lastMeta.asn,
          ip: warm.ip || lastMeta.ip,
          proto: warm.proto || lastMeta.proto
        };
      }
    }
    if (!lastMeta.colo && !ctx.signal.aborted) {
      const upColo = await fetchColoFromUp(ctx.signal);
      if (upColo) lastMeta.colo = upColo;
    }

    applyClientServerUi(lastMeta);
    const srvInfo = formatServerLabel(lastMeta.colo);
    const serverLabel = srvInfo.main;
    const protoLabel = formatProtocol(lastMeta.proto);
    const clientSummary = [lastMeta.clientCity, lastMeta.clientCountry].filter(Boolean).join(', ') || lastMeta.ip || 'Unknown';
    log(`Client: ${clientSummary}${lastMeta.asn ? ' (AS' + lastMeta.asn + ')' : ''}  →  Server: ${serverLabel} via ${protoLabel}`, 'ok');

    const totalProbes = 10;
    const rtts = [];
    let failures = 0;

    for (let i = 0; i < totalProbes; i++) {
      if (ctx.signal.aborted) return null;
      const res = await timedProbe(ctx.signal, 3500);
      if (res.aborted) return null;
      if (res.ok) rtts.push(res.rtt);
      else failures++;
      await sleep(75, ctx.signal);
    }

    const lossPct = (failures / totalProbes) * 100;
    if (!rtts.length) {
      log(`All ${totalProbes} latency probes failed (${lossPct.toFixed(1)}% loss).`, 'error');
      return { ping: null, jitter: null, loss: lossPct, server: serverLabel, client: clientSummary, proto: protoLabel };
    }

    // Use median RTT for resistance to single OS/tab scheduling spikes
    const ping   = Math.round(percentile(rtts, 0.5));
    const jitter = Math.round(meanAbsJitter(rtts));

    log(
      `Idle latency: ${ping} ms median  ·  Jitter: ${jitter} ms  ·  Loss: ${lossPct.toFixed(1)}% (${rtts.length}/${totalProbes})`,
      lossPct > 0 ? 'warn' : 'ok'
    );
    return { ping, jitter, loss: lossPct, server: serverLabel, client: clientSummary, proto: protoLabel };
  }

  // ── 2. Quick probe to pick adaptive chunk size & parallel streams ──
  function probeDownloadSpeed(ctx) {
    return new Promise((resolve) => {
      if (ctx.signal.aborted) return resolve(0);
      const size = 1024 * 1024; // 1 MB quick estimate
      const xhr = new XMLHttpRequest();
      trackAbortableXhr(ctx, xhr);
      const t0 = performance.now();
      let settled = false;
      const finish = (mbps) => { if (!settled) { settled = true; clearTimeout(guard); resolve(mbps); } };
      const guard = setTimeout(() => { try { xhr.abort(); } catch (_) {} finish(0); }, 4000);

      xhr.open('GET', `${DOWN_URL}?bytes=${size}&_=${Math.random()}`, true);
      xhr.responseType = 'arraybuffer';
      xhr.onprogress = (e) => {
        if (e.loaded >= 262144 && (performance.now() - t0) > 1200) {
          const secs = (performance.now() - t0) / 1000;
          try { xhr.abort(); } catch (_) {}
          finish((e.loaded * 8) / (secs * 1e6));
        }
      };
      xhr.onload = () => {
        const secs = (performance.now() - t0) / 1000;
        finish(secs > 0 ? (size * 8) / (secs * 1e6) : 0);
      };
      xhr.onerror = () => finish(0);
      xhr.onabort = () => finish(0);
      xhr.send();
    });
  }

  function pickDownloadConfig(estMbps) {
    if (estMbps > 0 && estMbps < 5)   return { chunk: 512 * 1024,       streams: 2 };
    if (estMbps > 0 && estMbps < 25)  return { chunk: 2 * 1024 * 1024,  streams: 4 };
    if (estMbps < 150)                return { chunk: 10 * 1024 * 1024, streams: 4 };
    if (estMbps < 600)                return { chunk: 25 * 1024 * 1024, streams: 6 };
    return                                   { chunk: 50 * 1024 * 1024, streams: 6 };
  }

  function pickUploadConfig(estMbps) {
    // Keep chunks <= 2 MB: speed.cloudflare.com/__up responds in ~90-120ms for 1-2 MB
    // but can stall for 10s-200s+ inside the worker on 4-8 MB single POSTs.
    if (estMbps > 0 && estMbps < 5)   return { chunk: 256 * 1024,      streams: 2 };
    if (estMbps > 0 && estMbps < 20)  return { chunk: 512 * 1024,      streams: 3 };
    if (estMbps < 100)                return { chunk: 1024 * 1024,     streams: 4 };
    if (estMbps < 400)                return { chunk: 2 * 1024 * 1024, streams: 4 };
    return                                   { chunk: 2 * 1024 * 1024, streams: 6 };
  }

  // ── 3. Adaptive Parallel Download Test (aggregate bytes / time) ──
  async function measureDownload(ctx) {
    setPhase('dl');
    speedLabel.textContent = 'DOWNLOADING';
    speedLabel.classList.remove('rating-desc');
    log('Probing download capacity...', 'info');

    const est = await probeDownloadSpeed(ctx);
    if (ctx.signal.aborted) return null;

    const cfg = pickDownloadConfig(est);
    log(`Download profile: ${cfg.streams} streams × ${(cfg.chunk / 1048576).toFixed(cfg.chunk < 1048576 ? 1 : 0)} MB`, 'info');

    const DURATION = 10000;
    const WARMUP   = 1500;
    const startTime = performance.now();
    let totalBytes  = 0;
    let steadyStart = null;
    let steadyBytes = 0;
    let lastTickTime  = startTime;
    let lastTickBytes = 0;
    let lastLogTime   = startTime;
    let emaMbps = 0;
    const samples = [];

    const stopLoadedPing = startLoadedLatencySampler(ctx);

    const stopTimer = setTimeout(() => {
      ctx.xhrs.forEach((x) => { try { x.abort(); } catch (_) {} });
    }, DURATION);

    const sampler = setInterval(() => {
      if (ctx.signal.aborted) return;
      const now = performance.now();
      const dt = (now - lastTickTime) / 1000;
      const db = totalBytes - lastTickBytes;
      if (dt <= 0) return;

      const instMbps = (db * 8) / (dt * 1e6);
      emaMbps = emaMbps === 0 ? instMbps : emaMbps * 0.45 + instMbps * 0.55;
      setGauge(emaMbps, false);

      if (now - startTime >= WARMUP) {
        if (steadyStart === null) {
          steadyStart = now;
          steadyBytes = totalBytes;
        }
        samples.push(instMbps);
        if (now - lastLogTime >= 1000) {
          log(`  ↓ ${instMbps.toFixed(1)} Mbps (${mbpsToGbps(instMbps)} Gbps)`, 'info');
          lastLogTime = now;
        }
      }

      lastTickTime = now;
      lastTickBytes = totalBytes;
    }, 150);

    function downloadOnce() {
      return new Promise((resolve) => {
        if (ctx.signal.aborted || performance.now() - startTime >= DURATION) return resolve();
        const xhr = new XMLHttpRequest();
        trackAbortableXhr(ctx, xhr);
        let prevLoaded = 0;

        xhr.open('GET', `${DOWN_URL}?bytes=${cfg.chunk}&_=${Math.random()}`, true);
        xhr.responseType = 'arraybuffer';
        xhr.onprogress = (e) => {
          const delta = e.loaded - prevLoaded;
          if (delta > 0) {
            totalBytes += delta;
            prevLoaded = e.loaded;
          }
        };
        xhr.onloadend = () => resolve();
        xhr.onerror   = () => resolve();
        xhr.onabort   = () => resolve();
        xhr.send();
      });
    }

    async function worker() {
      while (!ctx.signal.aborted && performance.now() - startTime < DURATION) {
        await downloadOnce();
      }
    }

    await Promise.all(Array.from({ length: cfg.streams }, () => worker()));
    clearTimeout(stopTimer);
    clearInterval(sampler);
    const loadedPing = stopLoadedPing();

    if (ctx.signal.aborted) return null;

    const endTime = performance.now();
    let finalMbps = 0;
    if (steadyStart !== null && endTime > steadyStart + 250) {
      finalMbps = ((totalBytes - steadyBytes) * 8) / (((endTime - steadyStart) / 1000) * 1e6);
    } else if (endTime > startTime) {
      finalMbps = (totalBytes * 8) / (((endTime - startTime) / 1000) * 1e6);
    }

    const peakMbps = samples.length ? percentile(samples, 0.9) : finalMbps;
    const loadedNote = loadedPing != null ? `  ·  Loaded ping: ${loadedPing} ms` : '';
    log(`Download complete: ${formatSpeed(finalMbps)} Mbps (p90 ${formatSpeed(peakMbps)} Mbps)${loadedNote}`, 'ok');
    return { mbps: finalMbps, peak: peakMbps, loadedPing };
  }

  // ── 4. Adaptive Parallel Upload Test (aggregate bytes, <=2MB chunks, safe fallback) ──
  async function pickUploadEndpoint(ctx) {
    const tiny = new Blob([new Uint8Array(4096)], { type: 'text/plain' });
    for (const url of UP_URLS) {
      if (ctx.signal.aborted) return null;
      try {
        const res = await fetch(`${url}?_=${Math.random()}`, {
          method: 'POST',
          body: tiny,
          cache: 'no-store',
          mode: 'cors',
          signal: ctx.signal
        });
        if (res.ok || res.status === 204) return url;
        log(`  Upload probe ${url} returned HTTP ${res.status}`, 'warn');
      } catch (err) {
        log(`  Upload probe ${url} failed: ${err && err.message ? err.message : 'network error'}`, 'warn');
      }
    }
    return null;
  }

  async function measureUpload(ctx, dlHintMbps) {
    setPhase('ul');
    speedLabel.textContent = 'UPLOADING';
    setGauge(0, true);
    log('Selecting upload endpoint...', 'info');

    const endpoint = await pickUploadEndpoint(ctx);
    if (ctx.signal.aborted) return null;
    if (!endpoint) {
      log('Upload endpoints unreachable (check network/CORS).', 'warn');
      return { mbps: 0, peak: 0, loadedPing: null };
    }

    const cfg = pickUploadConfig(dlHintMbps > 0 ? Math.min(dlHintMbps * 0.6, 500) : 50);
    const rawBuf = makeIncompressibleBuffer(cfg.chunk);
    const payload = new Blob([rawBuf], { type: 'text/plain' });
    const hostLabel = endpoint.includes('cloudflare') ? 'Cloudflare' : 'api.gbps.me';
    log(`Upload profile: ${cfg.streams} streams × ${(cfg.chunk / 1048576).toFixed(cfg.chunk < 1048576 ? 2 : 0)} MB → ${hostLabel}`, 'info');

    const DURATION = 8500;
    const WARMUP   = 1200;
    const CHUNK_TIMEOUT = 5500;
    const startTime = performance.now();
    let totalBytes  = 0;
    let steadyStart = null;
    let steadyBytes = 0;
    let lastTickTime  = startTime;
    let lastTickBytes = 0;
    let lastLogTime   = startTime;
    let emaMbps = 0;
    let consecutiveErrors = 0;
    let useFetchFallback = false;
    let fallbackLogged = false;
    let loggedErrCount = 0;
    const samples = [];

    const stopLoadedPing = startLoadedLatencySampler(ctx);

    const stopTimer = setTimeout(() => {
      ctx.xhrs.forEach((x) => { try { x.abort(); } catch (_) {} });
    }, DURATION);

    const sampler = setInterval(() => {
      if (ctx.signal.aborted) return;
      const now = performance.now();
      const dt = (now - lastTickTime) / 1000;
      const db = totalBytes - lastTickBytes;
      if (dt <= 0) return;

      // If XHR upload.onprogress produced zero bytes after 2s, switch workers to preflight-free fetch
      if (!useFetchFallback && totalBytes === 0 && (now - startTime) >= 2000) {
        useFetchFallback = true;
        if (!fallbackLogged) {
          fallbackLogged = true;
          log('  Switching upload transport to compatibility mode (fetch)...', 'info');
        }
        ctx.xhrs.forEach((x) => { try { x.abort(); } catch (_) {} });
      }

      const instMbps = (db * 8) / (dt * 1e6);
      emaMbps = emaMbps === 0 ? instMbps : emaMbps * 0.45 + instMbps * 0.55;
      setGauge(emaMbps, true);

      if (now - startTime >= WARMUP) {
        if (steadyStart === null) {
          steadyStart = now;
          steadyBytes = totalBytes;
        }
        if (instMbps > 0 || totalBytes > 0) samples.push(instMbps);
        if (now - lastLogTime >= 1000) {
          log(`  ↑ ${instMbps.toFixed(1)} Mbps (${mbpsToGbps(instMbps)} Gbps)`, 'info');
          lastLogTime = now;
        }
      }

      lastTickTime = now;
      lastTickBytes = totalBytes;
    }, 150);

    function logUploadError(detail) {
      if (loggedErrCount < 3) {
        loggedErrCount++;
        log(`  Upload chunk issue: ${detail}`, 'warn');
      }
    }

    function uploadOnceXhr() {
      return new Promise((resolve) => {
        if (ctx.signal.aborted || performance.now() - startTime >= DURATION) return resolve();
        const xhr = new XMLHttpRequest();
        trackAbortableXhr(ctx, xhr);
        let prevLoaded = 0;
        let finished = false;
        const done = () => { if (!finished) { finished = true; clearTimeout(chunkTimer); resolve(); } };
        const chunkTimer = setTimeout(() => { try { xhr.abort(); } catch (_) {} done(); }, CHUNK_TIMEOUT);

        xhr.open('POST', `${endpoint}?_=${Math.random()}`, true);
        xhr.upload.onprogress = (e) => {
          const delta = e.loaded - prevLoaded;
          if (delta > 0) {
            totalBytes += delta;
            prevLoaded = e.loaded;
          }
        };
        xhr.onload = () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            consecutiveErrors = 0;
            // Fallback accounting in case browser/proxy suppressed upload.onprogress
            const remaining = payload.size - prevLoaded;
            if (remaining > 0) totalBytes += remaining;
          } else {
            consecutiveErrors++;
            logUploadError(`HTTP ${xhr.status}`);
          }
          done();
        };
        xhr.onerror = () => {
          consecutiveErrors++;
          logUploadError('network/CORS error');
          useFetchFallback = true;
          done();
        };
        xhr.onabort = () => done();
        xhr.send(payload);
      });
    }

    async function uploadOnceFetch() {
      if (ctx.signal.aborted || performance.now() - startTime >= DURATION) return;
      const smallPayload = cfg.chunk > 1024 * 1024 ? new Blob([rawBuf.subarray(0, 1024 * 1024)], { type: 'text/plain' }) : payload;
      const ctrl = new AbortController();
      const t = setTimeout(() => ctrl.abort(), CHUNK_TIMEOUT);
      const onAbort = () => ctrl.abort();
      ctx.signal.addEventListener('abort', onAbort, { once: true });
      try {
        const res = await fetch(`${endpoint}?_=${Math.random()}`, {
          method: 'POST',
          body: smallPayload,
          cache: 'no-store',
          mode: 'cors',
          signal: ctrl.signal
        });
        if (res.ok || res.status === 204) {
          consecutiveErrors = 0;
          totalBytes += smallPayload.size;
        } else {
          consecutiveErrors++;
          logUploadError(`HTTP ${res.status}`);
        }
      } catch (err) {
        if (!ctx.signal.aborted) {
          consecutiveErrors++;
          logUploadError(err && err.name === 'AbortError' ? 'chunk timed out' : (err && err.message ? err.message : 'network error'));
        }
      } finally {
        clearTimeout(t);
        ctx.signal.removeEventListener('abort', onAbort);
      }
    }

    async function worker() {
      while (!ctx.signal.aborted && performance.now() - startTime < DURATION && consecutiveErrors < 6) {
        if (useFetchFallback) await uploadOnceFetch();
        else await uploadOnceXhr();
      }
    }

    await Promise.all(Array.from({ length: cfg.streams }, () => worker()));
    clearTimeout(stopTimer);
    clearInterval(sampler);
    const loadedPing = stopLoadedPing();

    if (ctx.signal.aborted) return null;

    const endTime = performance.now();
    let finalMbps = 0;
    if (steadyStart !== null && endTime > steadyStart + 250 && (totalBytes - steadyBytes) > 0) {
      finalMbps = ((totalBytes - steadyBytes) * 8) / (((endTime - steadyStart) / 1000) * 1e6);
    } else if (endTime > startTime && totalBytes > 0) {
      finalMbps = (totalBytes * 8) / (((endTime - startTime) / 1000) * 1e6);
    }

    const peakMbps = samples.length ? percentile(samples, 0.9) : finalMbps;
    const loadedNote = loadedPing != null ? `  ·  Loaded ping: ${loadedPing} ms` : '';
    if (finalMbps <= 0) {
      log('Upload test could not measure throughput.', 'warn');
    } else {
      log(`Upload complete: ${formatSpeed(finalMbps)} Mbps (p90 ${formatSpeed(peakMbps)} Mbps)${loadedNote}`, 'ok');
    }
    return { mbps: finalMbps, peak: peakMbps, loadedPing };
  }

  function resetUiState() {
    liveSpeed.style.color = '';
    liveSpeed.classList.remove('rating');
    speedLabel.classList.remove('rating-desc');
    ['dl-val', 'ul-val', 'ping-val'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) { el.textContent = '—'; el.classList.add('result-placeholder'); }
    });
    ['dl-gbps', 'ul-gbps'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.textContent = '—';
    });
    ['card-dl', 'card-ul', 'card-ping'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.classList.remove('has-value', 'active');
    });
    ['ping', 'dl', 'ul', 'done'].forEach((p) => {
      const el = document.getElementById(`phase-${p}`);
      if (el) el.className = 'phase-item';
    });
    ['info-proto', 'info-jitter', 'info-loss', 'info-loaded'].forEach((id) => {
      const el = document.getElementById(id);
      if (el) el.textContent = '—';
    });
    logPanel.innerHTML = '';
    setGauge(0, false);
  }

  function finishButton(label = 'RUN AGAIN') {
    startBtn.disabled = false;
    startBtn.classList.remove('running', 'is-stop');
    startBtn.textContent = label;
    activeRun = null;
  }

  window.stopTest = function stopTest() {
    if (!activeRun) return;
    activeRun.controller.abort();
    activeRun.xhrs.forEach((x) => { try { x.abort(); } catch (_) {} });
    log('Test stopped by user.', 'warn');
    speedLabel.textContent = 'CANCELLED';
    setPhase(null);
    setGauge(0, false);
    finishButton('BEGIN TEST');
  };

  window.runTest = async function runTest() {
    // Clicking while running cancels cleanly
    if (activeRun) {
      window.stopTest();
      return;
    }

    const controller = new AbortController();
    const ctx = { controller, signal: controller.signal, xhrs: new Set() };
    activeRun = ctx;

    resetUiState();
    startBtn.disabled = false;
    startBtn.classList.add('running', 'is-stop');
    startBtn.textContent = 'STOP TEST';

    log('Diagnostic session started.', 'info');

    // 1. Latency, jitter & real loss
    document.getElementById('card-ping').classList.add('active');
    const pr = await measurePing(ctx);
    document.getElementById('card-ping').classList.remove('active');
    if (!pr || ctx.signal.aborted) return;

    markDone('ping');
    const pingEl = document.getElementById('ping-val');
    if (pr.ping !== null) {
      pingEl.classList.remove('result-placeholder');
      document.getElementById('card-ping').classList.add('has-value');
      animateValue(pingEl, pr.ping);
      document.getElementById('info-jitter').textContent = `${pr.jitter} ms`;
    } else {
      pingEl.textContent = '—';
      document.getElementById('info-jitter').textContent = '—';
    }
    document.getElementById('info-loss').textContent = `${pr.loss.toFixed(1)}%`;

    // 2. Download
    document.getElementById('card-dl').classList.add('active');
    const dl = await measureDownload(ctx);
    document.getElementById('card-dl').classList.remove('active');
    if (!dl || ctx.signal.aborted) return;

    markDone('dl');
    setGauge(0, false);
    const dlEl = document.getElementById('dl-val');
    dlEl.classList.remove('result-placeholder');
    document.getElementById('card-dl').classList.add('has-value');
    animateValue(dlEl, parseFloat(dl.mbps.toFixed(1)));
    document.getElementById('dl-gbps').textContent = mbpsToGbps(dl.mbps);
    speedLabel.textContent = 'DOWNLOAD DONE';
    await sleep(450, ctx.signal);
    if (ctx.signal.aborted) return;

    // 3. Upload
    document.getElementById('card-ul').classList.add('active');
    const ul = await measureUpload(ctx, dl.mbps);
    document.getElementById('card-ul').classList.remove('active');
    if (!ul || ctx.signal.aborted) return;

    markDone('ul');
    const ulEl = document.getElementById('ul-val');
    ulEl.classList.remove('result-placeholder');
    document.getElementById('card-ul').classList.add('has-value');
    animateValue(ulEl, parseFloat(ul.mbps.toFixed(1)));
    document.getElementById('ul-gbps').textContent = mbpsToGbps(ul.mbps);

    // 4. Final summary + rating
    setPhase('done');
    markDone('done');
    const rating = getSpeedRating(dl.mbps);
    setGauge(dl.mbps, false);
    liveSpeed.textContent = rating.label;
    liveSpeed.style.color = rating.color;
    liveSpeed.classList.add('rating');
    liveGbps.textContent = mbpsToGbps(dl.mbps);
    speedLabel.textContent = rating.desc;
    speedLabel.classList.add('rating-desc');

    const loadedEl = document.getElementById('info-loaded');
    const worstLoaded = [dl.loadedPing, ul.loadedPing].filter((v) => v != null);
    if (loadedEl) {
      loadedEl.textContent = worstLoaded.length ? `${Math.max(...worstLoaded)} ms` : '—';
    }

    const dlLoadedDelta = (pr.ping !== null && dl.loadedPing !== null) ? Math.max(0, dl.loadedPing - pr.ping) : null;
    const ulLoadedDelta = (pr.ping !== null && ul.loadedPing !== null) ? Math.max(0, ul.loadedPing - pr.ping) : null;
    const bloatText = (dlLoadedDelta !== null || ulLoadedDelta !== null)
      ? `  ·  Bufferbloat: ↓ +${dlLoadedDelta ?? '—'}ms / ↑ +${ulLoadedDelta ?? '—'}ms`
      : '';

    log('─────────────────────────────────────', '');
    log(
      `RESULT  ↓ ${formatSpeed(dl.mbps)} Mbps  ↑ ${formatSpeed(ul.mbps)} Mbps  Ping ${pr.ping ?? '—'} ms  Jitter ${pr.jitter ?? '—'} ms  Loss ${pr.loss.toFixed(1)}%${bloatText}`,
      'ok'
    );
    log(`RATING: ${rating.label} — ${rating.fullDesc}`, rating.label === 'SLOW' ? 'warn' : 'ok');

    const result = {
      ping: pr.ping,
      jitter: pr.jitter !== null ? `${pr.jitter} ms` : '—',
      loss: `${pr.loss.toFixed(1)}%`,
      dl: Number(dl.mbps.toFixed(1)),
      ul: Number(ul.mbps.toFixed(1)),
      dlLoaded: dl.loadedPing,
      ulLoaded: ul.loadedPing,
      client: pr.client,
      server: pr.server,
      proto: pr.proto,
      t: Date.now()
    };

    finishButton('RUN AGAIN');
    window.dispatchEvent(new CustomEvent('gbps:complete', { detail: result }));
  };
})();
