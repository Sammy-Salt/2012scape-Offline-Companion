/* World map (2012Scape, build 727).
   Tiles are rendered from the game cache (data-pipeline/cache/render_map.py); NPC spawns come from Darkan's world server data.
   Leaflet CRS.Simple: lat = game y, lng = game x. Tile zoom z = Leaflet zoom + 5 (4 pixels per game tile at z7). */
(function () {
  'use strict';
  var LAYERS = window.WAYFINDER_LAYERS, NPCS = window.WAYFINDER_NPCS || {};
  var ZOOM_SHIFT = 5, UNDERGROUND_Y = 6400;
  var $ = function (id) { return document.getElementById(id); };
  var search = $('mapSearch'), show = $('mapShow'), floor = $('mapFloor'), status = $('mapStatus'), results = $('mapResults');
  var map, tiles, layerName = null, markers = L.layerGroup(), pin = null, readout;

  var CATEGORIES = {
    'Banks': function (n) { return n === 'Banker' || n === 'Bank tutor'; },
    'Fishing spots': function (n) { return n === 'Fishing spot'; },
    'Shopkeepers': function (n) { return /(shop ?keeper|shop assistant|general store|storeman|store owner)/i.test(n); },
    'Slayer masters': function (n) { return /^(Turael|Mazchna|Vannaka|Chaeldar|Sumona|Duradel|Kuradal|Spria|Lapalok)$/.test(n); },
    'Bankers and tutors': null
  };
  delete CATEGORIES['Bankers and tutors'];

  var DarkanTiles = L.TileLayer.extend({
    initialize: function (def) {
      this._def = def;
      var bounds = function (d) { return L.latLngBounds([d.minY * 64, d.minX * 64], [(d.maxY + 1) * 64, (d.maxX + 1) * 64]); };
      L.TileLayer.prototype.initialize.call(this, '', {
        tileSize: 256, minNativeZoom: -ZOOM_SHIFT, maxNativeZoom: 7 - ZOOM_SHIFT, minZoom: -ZOOM_SHIFT + 2, maxZoom: 7 - ZOOM_SHIFT + 2,
        noWrap: true, bounds: bounds(def), errorTileUrl: 'data:image/gif;base64,R0lGODlhAQABAAAAACH5BAEKAAEALAAAAAABAAEAAAICTAEAOw=='
      });
    },
    getTileUrl: function (c) {
      var z = c.z + ZOOM_SHIFT, m = this._def.yOffset >> (7 - z);
      return this._def.dir + '/' + z + '/' + c.x + '/' + (m + c.y) + '.png';
    }
  });

  function bounds(def) {
    return L.latLngBounds([def.minY * 64, def.minX * 64], [(def.maxY + 1) * 64, (def.maxX + 1) * 64]);
  }

  function setLayer(name, center, zoom) {
    var def = LAYERS[name];
    if (!def) return;
    if (tiles) map.removeLayer(tiles);
    tiles = new DarkanTiles(def).addTo(map);
    layerName = name;
    floor.value = name;
    map.setMaxBounds(bounds(def).pad(0.15));
    map.setView(center || [def.start[1], def.start[0]], zoom === undefined ? 0 : zoom, { animate: false });
    clearMarkers();
  }

  function clearMarkers() { markers.clearLayers(); }
  // Which tile set a coordinate belongs to, or '' when no tiles were rendered there (instances, minigames).
  function layerOf(y, x) {
    var name = y >= UNDERGROUND_Y ? 'underground' : 'surface', d = LAYERS[name];
    if (x === undefined) return name;
    return x >= d.minX * 64 && x < (d.maxX + 1) * 64 && y >= d.minY * 64 && y < (d.maxY + 1) * 64 ? name : '';
  }
  function esc(t) { return String(t).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }

  function showNames(names, label) {
    var pts = [], total = 0;
    names.forEach(function (n) { (NPCS[n] ? NPCS[n].at : []).forEach(function (p) { if (layerOf(p[1], p[0])) pts.push({ n: n, p: p }); }); });
    if (!pts.length) { status.textContent = 'No known spawns for ' + label + '.'; return; }
    var counts = { surface: 0, underground: 0 };
    pts.forEach(function (s) { counts[layerOf(s.p[1], s.p[0])]++; });
    var target = counts[layerName] >= counts[layerName === 'surface' ? 'underground' : 'surface'] ? layerName : (layerName === 'surface' ? 'underground' : 'surface');
    if (target !== layerName) setLayer(target);
    clearMarkers();
    var ll = [];
    pts.forEach(function (s) {
      if (layerOf(s.p[1], s.p[0]) !== target) return;
      var m = L.circleMarker([s.p[1] + 0.5, s.p[0] + 0.5], { radius: 6, weight: 2, color: '#111', fillColor: '#ffcf33', fillOpacity: 0.95 });
      m.bindPopup('<strong>' + esc(s.n) + '</strong><span>Level ' + (NPCS[s.n].lvl || 0) + '</span><span class="muted">x ' + s.p[0] + ', y ' + s.p[1] + (s.p[2] ? ', plane ' + s.p[2] : '') + '</span>');
      m.addTo(markers); ll.push(m.getLatLng()); total++;
    });
    var other = pts.length - total;
    status.textContent = label + ': ' + total + ' on the ' + target + (other ? ' (' + other + ' more on the ' + (target === 'surface' ? 'underground' : 'surface') + ' layer)' : '');
    if (ll.length === 1) map.setView(ll[0], 2); else if (ll.length) map.fitBounds(L.latLngBounds(ll).pad(0.2), { maxZoom: 1 });
  }

  function onSearch() {
    var q = search.value.trim().toLowerCase();
    results.innerHTML = '';
    if (q.length < 2) { results.hidden = true; return; }
    var hits = Object.keys(NPCS).filter(function (n) { return n.toLowerCase().indexOf(q) !== -1; })
      .sort(function (a, b) { var A = a.toLowerCase().indexOf(q), B = b.toLowerCase().indexOf(q); return A - B || a.localeCompare(b); }).slice(0, 40);
    if (!hits.length) { results.innerHTML = '<p class="empty">Nothing found.</p>'; results.hidden = false; return; }
    hits.forEach(function (n) {
      var b = document.createElement('button');
      b.type = 'button';
      b.innerHTML = esc(n) + '<small>level ' + (NPCS[n].lvl || 0) + ' · ' + NPCS[n].at.length + ' spawn' + (NPCS[n].at.length === 1 ? '' : 's') + '</small>';
      b.addEventListener('click', function () { results.hidden = true; search.value = n; showNames([n], n); });
      results.appendChild(b);
    });
    results.hidden = false;
  }

  function dropPin(latlng) {
    var x = Math.floor(latlng.lng), y = Math.floor(latlng.lat);
    if (pin) map.removeLayer(pin);
    pin = L.marker([y + 0.5, x + 0.5], {
      icon: L.divIcon({ className: 'map-pin', iconSize: [26, 36], iconAnchor: [13, 34],
        html: '<svg width="26" height="36" viewBox="0 0 26 36"><path d="M13 1C6.4 1 1 6.3 1 12.8 1 21 13 35 13 35s12-14 12-22.2C25 6.3 19.6 1 13 1z"/><circle cx="13" cy="13" r="4.5"/></svg>' })
    }).addTo(map);
    pin.bindPopup('<div class="pin-card"><strong>x ' + x + ', y ' + y + '</strong><span class="muted">' + (layerOf(y) === 'underground' ? 'Underground' : 'Surface') + '</span><button type="button" id="pinRemove">Remove pin</button></div>').openPopup();
  }

  function init() {
    map = L.map('map', { crs: L.CRS.Simple, zoomSnap: 0.5, zoomControl: true, attributionControl: false, zoomDelta: 1, inertia: true, preferCanvas: true });
    markers.addTo(map);
    Object.keys(CATEGORIES).forEach(function (k) { var o = document.createElement('option'); o.value = k; o.textContent = k; show.appendChild(o); });
    var p = new URLSearchParams(location.search), qx = parseInt(p.get('x'), 10), qy = parseInt(p.get('y'), 10);
    if (isFinite(qx) && isFinite(qy)) { setLayer(layerOf(qy), [qy + 0.5, qx + 0.5], 2); dropPin({ lat: qy, lng: qx }); }
    else setLayer('surface');

    readout = L.control({ position: 'bottomleft' });
    readout.onAdd = function () { var d = L.DomUtil.create('div', 'map-readout'); this._d = d; return d; };
    readout.addTo(map);
    map.on('mousemove', function (e) { readout._d.textContent = 'x ' + Math.floor(e.latlng.lng) + ', y ' + Math.floor(e.latlng.lat); });
    map.on('mouseout', function () { readout._d.textContent = ''; });
    map.on('click', function (e) { results.hidden = true; dropPin(e.latlng); });
    map.on('popupopen', function () {
      var b = document.getElementById('pinRemove');
      if (b) b.addEventListener('click', function () { if (pin) { map.removeLayer(pin); pin = null; } map.closePopup(); });
    });
    floor.addEventListener('change', function () { setLayer(floor.value); status.textContent = ''; });
    show.addEventListener('change', function () {
      var k = show.value;
      if (!k) { clearMarkers(); status.textContent = ''; return; }
      showNames(Object.keys(NPCS).filter(CATEGORIES[k]), k);
    });
    search.addEventListener('input', onSearch);
    search.addEventListener('keydown', function (e) { if (e.key === 'Escape') { results.hidden = true; } });
  }

  if (window.L && LAYERS) init();
})();
