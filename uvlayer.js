/* UV index overlay for the gbps.me map (Open-Meteo data, no API key).
   Load AFTER the main inline script in index.html:  <script src="/uvlayer.js"></script> */
(function () {
  var COLS = 8, ROWS = 5;
  var STEPS = [[0, '#4ade80', 'Low'], [3, '#facc15', 'Moderate'], [6, '#fb923c', 'High'],
               [8, '#f87171', 'Very high'], [11, '#c084fc', 'Extreme']];
  var on = true, group = null, timer = null, aborter = null, started = false;
  try { if (localStorage.getItem('uvLayer') === '0') on = false; } catch (e) {}

  var css = document.createElement('style');
  css.textContent =
    '.uv-ctl{background:var(--glass,rgba(255,255,255,.85));color:var(--ink,#0b1b33);border:1px solid var(--glass-edge,rgba(0,0,0,.15));' +
    'border-radius:14px;padding:.45rem .6rem;font:600 .68rem "JetBrains Mono",ui-monospace,Menlo,Consolas,monospace;' +
    '-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 6px 18px -8px rgba(0,0,0,.35)}' +
    '.uv-ctl label{display:flex;align-items:center;gap:.4rem;cursor:pointer;text-transform:uppercase;letter-spacing:.06em}' +
    '.uv-leg{margin-top:.4rem;display:grid;gap:.2rem}.uv-leg[hidden]{display:none}' +
    '.uv-leg div{display:flex;align-items:center;gap:.4rem;font-weight:500;white-space:nowrap}' +
    '.uv-leg i{width:12px;height:12px;border-radius:3px;display:inline-block}' +
    '.uv-lbl{font:700 11px ui-monospace,Menlo,Consolas,monospace;color:#0b1b33;text-shadow:0 0 3px #fff,0 0 3px #fff;' +
    'text-align:center;line-height:18px;pointer-events:none}';
  document.head.appendChild(css);

  function getMap() { return typeof map !== 'undefined' ? map : null; }
  function colour(v) { var c = STEPS[0][1]; STEPS.forEach(function (s) { if (v >= s[0]) c = s[1]; }); return c; }

  function buildControl(m) {
    var ctl = L.control({ position: 'topright' });
    ctl.onAdd = function () {
      var d = L.DomUtil.create('div', 'uv-ctl');
      var rows = STEPS.map(function (s, i) {
        var nx = STEPS[i + 1];
        var range = nx ? (nx[0] - s[0] > 1 ? s[0] + '–' + (nx[0] - 1) : '' + s[0]) : s[0] + '+';
        return '<div><i style="background:' + s[1] + '"></i>' + range + ' ' + s[2] + '</div>';
      }).join('');
      d.innerHTML = '<label><input type="checkbox" id="uvToggle"' + (on ? ' checked' : '') + '> UV index</label>' +
                    '<div class="uv-leg" id="uvLeg"' + (on ? '' : ' hidden') + '>' + rows + '</div>';
      L.DomEvent.disableClickPropagation(d);
      d.querySelector('#uvToggle').addEventListener('change', function (e) {
        on = e.target.checked;
        try { localStorage.setItem('uvLayer', on ? '1' : '0'); } catch (x) {}
        d.querySelector('#uvLeg').hidden = !on;
        if (on) { group.addTo(m); refresh(); } else { m.removeLayer(group); }
      });
      return d;
    };
    ctl.addTo(m);
  }

  function refresh() {
    var m = getMap();
    if (!on || !m || !group) return;
    var b = m.getBounds().pad(0.1);
    var s = Math.max(b.getSouth(), -85), n = Math.min(b.getNorth(), 85);
    var w = b.getWest(), e = b.getEast();
    if (e - w > 360) { w = -180; e = 180; }
    var dLat = (n - s) / ROWS, dLng = (e - w) / COLS, cells = [], lats = [], lons = [];
    for (var r = 0; r < ROWS; r++) {
      for (var c = 0; c < COLS; c++) {
        var lat = n - dLat * (r + 0.5), lng = w + dLng * (c + 0.5);
        cells.push({ lat: lat, lng: lng,
          b: [[n - dLat * (r + 1), w + dLng * c], [n - dLat * r, w + dLng * (c + 1)]] });
        lats.push(lat.toFixed(2));
        lons.push((((lng + 540) % 360) - 180).toFixed(2));
      }
    }
    if (aborter) aborter.abort();
    aborter = new AbortController();
    var url = 'https://api.open-meteo.com/v1/forecast?latitude=' + lats.join(',') +
              '&longitude=' + lons.join(',') + '&current=uv_index&timezone=auto';
    fetch(url, { signal: aborter.signal })
      .then(function (res) { if (!res.ok) throw new Error('uv ' + res.status); return res.json(); })
      .then(function (data) {
        if (!on) return;
        var arr = Array.isArray(data) ? data : [data];
        group.clearLayers();
        cells.forEach(function (cell, i) {
          var v = arr[i] && arr[i].current ? arr[i].current.uv_index : null;
          if (v == null) return;
          L.rectangle(cell.b, { pane: 'uvPane', stroke: false, fillColor: colour(v),
            fillOpacity: v < 0.5 ? 0.25 : 0.55, interactive: false }).addTo(group);
          L.marker([cell.lat, cell.lng], { interactive: false, keyboard: false,
            icon: L.divIcon({ className: 'uv-lbl', html: String(Math.round(v)), iconSize: [24, 18] }) }).addTo(group);
        });
      })
      .catch(function () {});
  }

  function start(m) {
    started = true;
    var pane = m.createPane('uvPane');
    pane.style.zIndex = 250;
    pane.style.pointerEvents = 'none';
    pane.style.filter = 'blur(14px)';
    group = L.layerGroup();
    if (on) group.addTo(m);
    buildControl(m);
    m.on('moveend', function () { clearTimeout(timer); timer = setTimeout(refresh, 600); });
    setTimeout(refresh, 300);
  }

  var poll = setInterval(function () {
    var m = getMap();
    if (m && typeof L !== 'undefined' && !started) { clearInterval(poll); start(m); }
  }, 400);
})();
