/* UV index overlay for the gbps.me map (Open-Meteo data, no API key).
   Load AFTER the main inline script in index.html:  <script src="/uvlayer.js"></script> */
(function () {
  var COLS = 8, ROWS = 5;
  var STEPS = [[0, '#4ade80', 'Low'], [3, '#facc15', 'Moderate'], [6, '#fb923c', 'High'],
               [8, '#f87171', 'Very high'], [11, '#c084fc', 'Extreme']];
  var on = false, group = null, timer = null, aborter = null, started = false, statusCb = null;

  var css = document.createElement('style');
  css.textContent =
    '.uv-lbl{font:700 11px ui-monospace,Menlo,Consolas,monospace;color:#0b1b33;text-shadow:0 0 3px #fff,0 0 3px #fff;' +
    'text-align:center;line-height:18px;pointer-events:none}';
  document.head.appendChild(css);

  function getMap() { return typeof map !== 'undefined' ? map : null; }
  function colour(v) { var c = STEPS[0][1]; STEPS.forEach(function (s) { if (v >= s[0]) c = s[1]; }); return c; }
  function setStatus(busy, note) { if (statusCb) statusCb(busy, note); }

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
    setStatus(true, '');
    var url = 'https://api.open-meteo.com/v1/forecast?latitude=' + lats.join(',') +
              '&longitude=' + lons.join(',') + '&current=uv_index&timezone=auto';
    fetch(url, { signal: aborter.signal })
      .then(function (res) {
        if (!res.ok) throw new Error(res.status === 429 ? 'Rate limit reached, try again in a moment' : 'Data request failed (' + res.status + ')');
        return res.json();
      })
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
        setStatus(false, '');
      })
      .catch(function (err) {
        if (err && err.name === 'AbortError') return;
        if (!on) return;
        setStatus(false, (err && err.message) || 'Could not load UV data');
      });
  }

  function start(m) {
    if (started) return;
    started = true;
    var pane = m.createPane('uvPane');
    pane.style.zIndex = 250;
    pane.style.pointerEvents = 'none';
    pane.style.filter = 'blur(14px)';
    group = L.layerGroup();
    m.on('moveend', function () {
      if (!on) return;
      clearTimeout(timer);
      timer = setTimeout(refresh, 600);
    });
  }

  window.__uvLayer = {
    setEnabled: function (enable) {
      on = !!enable;
      if (!on) {
        if (aborter) { aborter.abort(); aborter = null; }
        clearTimeout(timer);
        setStatus(false, '');
        var m = getMap();
        if (m && group && m.hasLayer(group)) m.removeLayer(group);
        return;
      }
      var m = getMap();
      if (!m || typeof L === 'undefined') return;
      if (!started) start(m);
      if (group && !m.hasLayer(group)) group.addTo(m);
      refresh();
    },
    isEnabled: function () { return on; },
    onStatus: function (fn) { statusCb = typeof fn === 'function' ? fn : null; }
  };
})();
