// Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
// The 3D globe. Adapted from Health Eye (MNR.ONE) by the same author: CesiumJS engine, layer panel, pin cards,
// WHO outbreak news, NASA satellite overlays and weather on tap. Every live source is read by the browser itself.
(function () {
  const CESIUM = 'https://cdn.jsdelivr.net/npm/cesium@1.147.0/Build/Cesium/';
  const GIBS = 'https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/';
  const COLORS = ['#38bdf8', '#c084fc', '#f59e0b', '#fb7185', '#94a3b8', '#64748b', '#a3e635', '#22d3ee', '#f472b6', '#ef4444', '#facc15', '#34d399'];
  const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const FEVER = ['Fever, cause unspecified', 'Vector-borne', 'Enteric fever', 'Zoonotic', 'Encephalitis and meningitis'];
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  let C, viewer, OB, pts, whoPts, stateLabels = null, mark = null, started = false;
  let weeks = [], wi = [], order = [], startAt = [], pass = [], pos = [];
  let cur = 0, win = 52, timer = null, speed = 1, base = {}, sky = null, who = [], countries = null;
  const st = { group: '', disease: '', showIdsp: true, showWho: true };

  function loadCesium() {
    return new Promise((ok, bad) => {
      if (window.Cesium) return ok(window.Cesium);
      window.CESIUM_BASE_URL = CESIUM;
      const css = document.createElement('link'); css.rel = 'stylesheet'; css.href = CESIUM + 'Widgets/widgets.css'; document.head.appendChild(css);
      const s = document.createElement('script'); s.src = CESIUM + 'Cesium.js'; s.onload = () => ok(window.Cesium); s.onerror = () => bad(new Error('The globe engine could not load')); document.head.appendChild(s);
    });
  }
  const gibs = (layer, time, max, ext, credit) => new C.UrlTemplateImageryProvider({ url: `${GIBS}${layer}/default/${time}/GoogleMapsCompatible_Level${max}/{z}/{y}/{x}.${ext}`, maximumLevel: max, credit: new C.Credit(credit || 'Imagery: NASA GIBS') });
  const render = () => viewer && viewer.scene.requestRender();
  const weekLabel = k => { const y = Math.floor(weeks[k] / 100), w = weeks[k] % 100; return `${MONTHS[Math.min(11, Math.floor((w - 1) / 4.35))]} ${y} · week ${w}`; };
  const rowMonth = r => (r[6] && r[6].length >= 7 ? +r[6].slice(5, 7) - 1 : Math.min(11, Math.floor((r[8] - 1) / 4.35)));
  const km = (a, b, c, d) => { const R = 6371, p = Math.PI / 180, x = (d - b) * p * Math.cos(((a + c) / 2) * p), y = (c - a) * p; return R * Math.sqrt(x * x + y * y); };

  // ---------- India outbreaks: one point each, switched on and off by the time window and the filters ----------
  function buildPoints() {
    const uniq = [...new Set(OB.rows.map(r => r[7] * 100 + r[8]))].sort((a, b) => a - b);
    weeks = uniq; const at = new Map(uniq.map((v, i) => [v, i]));
    wi = OB.rows.map(r => at.get(r[7] * 100 + r[8]));
    order = OB.rows.map((_, i) => i).sort((a, b) => wi[a] - wi[b]);
    startAt = new Array(weeks.length + 1).fill(order.length);
    for (let k = order.length - 1; k >= 0; k--) startAt[wi[order[k]]] = k;
    for (let k = weeks.length - 1; k >= 0; k--) if (startAt[k] > startAt[k + 1]) startAt[k] = startAt[k + 1];
    pts = viewer.scene.primitives.add(new C.PointPrimitiveCollection());
    const scale = new C.NearFarScalar(3e5, 1.7, 9e6, 0.55);
    OB.rows.forEach((r, i) => {
      if (r[12] == null) { pos[i] = null; return; }
      const spread = r[14] ? 0.07 : 0.55, a = i * 2.399963, d = spread * Math.sqrt(((i * 9301 + 49297) % 233280) / 233280);
      const lat = r[12] + d * Math.sin(a), lon = r[13] + d * Math.cos(a);
      pos[i] = pts.add({ position: C.Cartesian3.fromDegrees(lon, lat, 1500), pixelSize: 5 + Math.min(13, Math.sqrt(r[4] || 1) / 1.6), color: C.Color.fromCssColorString(COLORS[r[3] % COLORS.length]).withAlpha(0.85),
        outlineColor: r[5] ? C.Color.WHITE : C.Color.BLACK.withAlpha(0.6), outlineWidth: r[5] ? 1.5 : 1, scaleByDistance: scale, show: false, id: { t: 'ob', i } });
    });
    cur = weeks.length - 1;
    $('gSlider').max = weeks.length - 1; $('gSlider').value = cur;
  }
  const inWin = i => wi[i] <= cur && (win === 0 || wi[i] > cur - win);
  function refilter() {
    pass = OB.rows.map(r => (st.group === '' || r[3] == st.group) && (st.disease === '' || r[2] == st.disease));
    redraw();
  }
  function redraw() {
    const tally = new Array(OB.groups.length).fill(0); let n = 0, cases = 0, deaths = 0;
    for (let i = 0; i < OB.rows.length; i++) {
      const p = pos[i]; const on = st.showIdsp && pass[i] && inWin(i);
      if (on) { const r = OB.rows[i]; tally[r[3]]++; n++; cases += r[4] || 0; deaths += r[5] || 0; }
      if (!p) continue;
      if (p.show !== on) p.show = on;
      if (on && win) { const age = (cur - wi[i]) / win, c = p.color; if (Math.abs(c.alpha - (0.9 - 0.6 * age)) > 0.04) p.color = C.Color.fromAlpha(c, 0.9 - 0.6 * age); }
      else if (on && p.color.alpha !== 0.8) p.color = C.Color.fromAlpha(p.color, 0.8);
    }
    $('gDate').innerHTML = `<b>${esc(weekLabel(cur))}</b><span>${win ? (win === 12 ? '12 weeks' : win === 52 ? '1 year' : win + ' weeks') + ' to this week' : 'all years to this week'}</span>`;
    $('gSum').innerHTML = `<b>${n.toLocaleString()}</b> outbreaks · <b>${cases.toLocaleString()}</b> cases · <b>${deaths.toLocaleString()}</b> deaths in view`;
    $('gLegend').innerHTML = OB.groups.map((g, k) => `<button data-g="${k}" class="${st.group !== '' && st.group != k ? 'off' : ''}"><i style="background:${COLORS[k % COLORS.length]}"></i>${esc(g)} <em>${tally[k].toLocaleString()}</em></button>`).join('');
    render();
  }
  function play(on) {
    clearInterval(timer); timer = null; $('gPlay').textContent = on ? 'Pause' : 'Play';
    if (!on) return;
    if (cur >= weeks.length - 1) cur = 0;
    if (!win) { win = 12; $('gWin').value = '12'; }
    timer = setInterval(() => { cur++; if (cur >= weeks.length - 1) { cur = weeks.length - 1; play(false); } $('gSlider').value = cur; redraw(); }, 110 / speed);
  }

  // ---------- cards ----------
  function card(html) { const el = $('gCard'); el.innerHTML = `<button id="gClose" aria-label="Close">×</button>${html}`; el.hidden = false; $('gClose').onclick = () => { el.hidden = true; }; }
  function seasonBars(rows) {
    const m = new Array(12).fill(0); rows.forEach(r => m[rowMonth(r)]++); const mx = Math.max(1, ...m);
    return `<div class="gBars">${m.map((v, k) => `<div title="${MONTHS[k]}: ${v}"><i style="height:${Math.max(3, 100 * v / mx)}%"></i><span>${MONTHS[k][0]}</span></div>`).join('')}</div>`;
  }
  const topDiseases = (rows, k = 3) => { const t = {}; rows.forEach(r => { t[r[2]] = (t[r[2]] || 0) + 1; }); return Object.entries(t).sort((a, b) => b[1] - a[1]).slice(0, k).map(([d, n]) => `${esc(OB.diseases[d])} (${n})`).join(', '); };
  function weather(lat, lon, slot) {
    fetch(`https://api.open-meteo.com/v1/forecast?latitude=${lat.toFixed(3)}&longitude=${lon.toFixed(3)}&current=temperature_2m,relative_humidity_2m,precipitation&daily=precipitation_sum&past_days=7&forecast_days=1&timezone=auto`).then(r => r.json()).then(j => {
      const c = j.current, rain = (j.daily && j.daily.precipitation_sum || []).reduce((a, b) => a + (b || 0), 0);
      const el = $(slot); if (el && c) el.innerHTML = `Weather there now: <b>${Math.round(c.temperature_2m)}°C</b>, humidity ${Math.round(c.relative_humidity_2m)}%, rain in the last week ${rain.toFixed(0)} mm <span class="gSrc">Open-Meteo</span>`;
    }).catch(() => {});
  }
  function obCard(i) {
    const r = OB.rows[i], state = OB.states[r[0]] || '', same = r[14] ? OB.rows.filter(x => x[12] === r[12] && x[13] === r[13]) : [];
    const syn = FEVER.includes(OB.groups[r[3]]) ? 'fever' : OB.groups[r[3]] === 'Diarrhoeal and foodborne' ? 'diarrhoea' : '';
    card(`<span class="gTag" style="background:${COLORS[r[3] % COLORS.length]}">${esc(OB.groups[r[3]])}</span>
      <h3>${esc(OB.diseases[r[2]])}</h3><p class="gSub">${esc(r[1])}${state ? ', ' + esc(state) : ''}</p>
      <p>${r[4] != null ? `<b>${r[4].toLocaleString()}</b> cases` : 'Cases not stated'}${r[5] ? ` · <b>${r[5]}</b> deaths` : ''}<br>${r[6] ? 'Started ' + esc(r[6]) + ' · ' : ''}reported in ${r[7]} week ${r[8]}</p>
      ${r[9] ? `<p>Laboratory found: <b>${esc(r[9])}</b></p>` : ''}
      <p><a href="${esc(OB.reports[r[10]])}" target="_blank" rel="noopener">Open the government report</a> <span class="gSrc">IDSP, NCDC</span></p>
      ${r[14] ? `<h4>This district since 2009</h4><p><b>${same.length}</b> outbreaks. Most often: ${topDiseases(same)}.</p><p class="gSmall">Outbreaks by month</p>${seasonBars(same)}` : '<p class="gSmall">Drawn at the state centre: this district name could not be placed on the map.</p>'}
      <p id="gWx" class="gSmall"></p>
      ${syn ? `<p><a href="#causes" data-syn="${syn}" data-state="${esc(state)}" class="gCause">What studies found when ${syn === 'fever' ? 'fever' : 'diarrhoea'} patients were tested${state ? ' in ' + esc(state) : ''}</a></p>` : ''}`);
    if (r[12] != null) weather(r[12], r[13], 'gWx');
  }
  function placeCard(name, lat, lon) {
    const idx = []; OB.rows.forEach((r, i) => { if (r[14] && Math.abs(r[12] - lat) < 1 && km(lat, lon, r[12], r[13]) <= 75) idx.push(i); });
    const near = idx.map(i => OB.rows[i]), last = weeks.length - 1, recent = idx.filter(i => wi[i] > last - 52).map(i => OB.rows[i]);
    const mon = new Date().getMonth(), thisMonth = near.filter(r => rowMonth(r) === mon);
    card(`<span class="gTag" style="background:#f2c14e;color:#111">Within 75 km</span><h3>${esc(name)}</h3>
      <p><b>${recent.length}</b> outbreaks in the last year of reports${recent.length ? ': ' + topDiseases(recent, 4) : ''}.</p>
      <h4>In ${MONTHS[mon]}, in past years</h4><p>${thisMonth.length ? topDiseases(thisMonth, 5) : 'No outbreak on record for this month.'}</p>
      <h4>Since 2009</h4><p><b>${near.length}</b> outbreaks.${near.length ? ' Most often: ' + topDiseases(near, 4) + '.' : ''}</p>${near.length ? '<p class="gSmall">Outbreaks by month</p>' + seasonBars(near) : ''}
      <p id="gWx" class="gSmall"></p><p class="gSmall">Counts cover outbreaks whose district could be placed on the map.</p>`);
    weather(lat, lon, 'gWx');
    if (mark) viewer.entities.remove(mark);
    mark = viewer.entities.add({ position: C.Cartesian3.fromDegrees(lon, lat, 2500), point: { pixelSize: 12, color: C.Color.fromCssColorString('#f2c14e'), outlineColor: C.Color.WHITE, outlineWidth: 2 },
      label: { text: name, font: '700 14px sans-serif', fillColor: C.Color.WHITE, outlineColor: C.Color.BLACK, outlineWidth: 4, style: C.LabelStyle.FILL_AND_OUTLINE, pixelOffset: new C.Cartesian2(0, -20) },
      ellipse: { semiMajorAxis: 75000, semiMinorAxis: 75000, height: 1000, fill: false, outline: true, outlineColor: C.Color.fromCssColorString('#f2c14e').withAlpha(0.8) } });
    viewer.camera.flyTo({ destination: C.Cartesian3.fromDegrees(lon, lat - 3.6, 700000), orientation: { heading: 0, pitch: C.Math.toRadians(-58), roll: 0 }, duration: 1.8 });
  }

  // ---------- world: WHO Disease Outbreak News, read live ----------
  function countriesIn(title) {
    let t = ' ' + title.toLowerCase().replace(/crimean[- ]congo|guinea[- ]worm|west nile/g, ' ') + ' '; const hits = [];
    Object.keys(countries).sort((a, b) => b.length - a.length).forEach(name => {
      const k = t.indexOf(name); if (k < 0) return;
      const before = t[k - 1], after = t[k + name.length];
      if (/[a-z]/.test(before) || /[a-z]/.test(after)) return;
      hits.push(name); t = t.slice(0, k) + ' '.repeat(name.length) + t.slice(k + name.length);
    });
    return hits;
  }
  async function loadWho() {
    try {
      const [cj, wj] = await Promise.all([fetch('data/countries.json').then(r => r.json()), fetch('https://www.who.int/api/news/diseaseoutbreaknews?$orderby=PublicationDate%20desc&$top=60&$select=Title,OverrideTitle,PublicationDate,ItemDefaultUrl').then(r => r.json())]);
      countries = cj;
      who = (wj.value || []).map(v => ({ title: String(v.Title || v.OverrideTitle || '').replace(/<[^>]+>/g, '').trim(), date: String(v.PublicationDate || '').slice(0, 10), url: v.ItemDefaultUrl ? 'https://www.who.int/emergencies/disease-outbreak-news/item' + v.ItemDefaultUrl : 'https://www.who.int/emergencies/disease-outbreak-news' })).filter(v => v.title);
      who.forEach(v => { v.places = countriesIn(v.title); });
      whoPts = viewer.entities.add(new C.Entity());
      const cutoff = new Date(Date.now() - 200 * 864e5).toISOString().slice(0, 10), seen = {};
      who.filter(v => v.date >= cutoff).forEach(v => v.places.forEach(p => {
        const key = countries[p].join(','); if (seen[key]) { seen[key].push(v); return; } seen[key] = [v];
        const [lat, lon] = countries[p];
        viewer.entities.add({ parent: whoPts, position: C.Cartesian3.fromDegrees(lon, lat, 3000), point: { pixelSize: 13, color: C.Color.fromCssColorString('#22d3ee'), outlineColor: C.Color.WHITE, outlineWidth: 2 },
          label: { text: v.title.split(/\s*[-–—]\s*|,\s/)[0].slice(0, 34), font: '600 12px sans-serif', fillColor: C.Color.WHITE, outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE, pixelOffset: new C.Cartesian2(0, -18), distanceDisplayCondition: new C.DistanceDisplayCondition(0, 2.2e7) },
          properties: { t: 'who', key } });
      }));
      viewer.__who = seen;
      $('gWhoList').innerHTML = who.slice(0, 8).map((v, k) => `<a href="${esc(v.url)}" target="_blank" rel="noopener"><b>${esc(v.date)}</b> ${esc(v.title)}</a>`).join('') + '<p class="gSrc">WHO Disease Outbreak News, read live</p>';
      render();
    } catch (e) { $('gWhoList').innerHTML = '<p class="gSmall">World outbreak news could not be read just now.</p>'; }
  }
  function whoCard(key) {
    const list = viewer.__who[key] || [];
    card(`<span class="gTag" style="background:#22d3ee;color:#111">World outbreak news</span><h3>${esc((list[0] && list[0].places.find(p => countries[p].join(',') === key) || '').replace(/\b\w/g, c => c.toUpperCase()))}</h3>` +
      list.map(v => `<p><b>${esc(v.date)}</b><br><a href="${esc(v.url)}" target="_blank" rel="noopener">${esc(v.title)}</a></p>`).join('') + '<p class="gSrc">WHO Disease Outbreak News. The pin sits at the country centre.</p>');
  }

  // ---------- NASA satellite overlays ----------
  const SKIES = { rain: ['IMERG_Precipitation_Rate', 6, 'png', 'Rain seen by satellites (NASA IMERG)'], heat: ['MODIS_Terra_Land_Surface_Temp_Day', 7, 'png', 'Daytime land surface temperature (NASA MODIS)'] };
  async function setSky(id) {
    if (sky) { viewer.imageryLayers.remove(sky); sky = null; }
    $('gSkyNote').textContent = '';
    if (SKIES[id]) {
      const [layer, max, ext, what] = SKIES[id]; let day = '';
      for (let back = 1; back <= 5 && !day; back++) {
        const d = new Date(Date.now() - back * 864e5).toISOString().slice(0, 10);
        try { const r = await fetch(`${GIBS}${layer}/default/${d}/GoogleMapsCompatible_Level${max}/3/3/5.${ext}`); if (r.ok && (await r.blob()).size > 900) day = d; } catch (e) { /* try the day before */ }
      }
      if (!day) { $('gSkyNote').textContent = 'NASA has no picture for the last five days.'; }
      else { sky = viewer.imageryLayers.addImageryProvider(gibs(layer, day, max, ext)); sky.alpha = 0.75; $('gSkyNote').textContent = `${what}. Picture of ${day}.`; }
    }
    render();
  }
  function setBase(which) {
    base.sat.show = base.names.show = which === 'sat'; base.night.show = which === 'night'; base.day.show = which === 'day';
    if (stateLabels) stateLabels.show = which !== 'sat';
    render();
  }

  // ---------- start ----------
  async function start(data) {
    if (started) return; started = true; OB = data;
    try { C = await loadCesium(); } catch (e) { $('gDate').textContent = String(e.message || e); return; }
    viewer = new C.Viewer('globe', { baseLayer: false, baseLayerPicker: false, geocoder: false, homeButton: false, sceneModePicker: false, navigationHelpButton: false, animation: false, timeline: false, fullscreenButton: false, infoBox: false, selectionIndicator: false, requestRenderMode: true, maximumRenderTimeChange: Infinity });
    window.__atlas = viewer;
    viewer.scene.globe.baseColor = C.Color.fromCssColorString('#060a12');
    base.day = viewer.imageryLayers.addImageryProvider(gibs('BlueMarble_ShadedRelief_Bathymetry', 'default', 8, 'jpeg', 'Imagery: NASA Blue Marble'));
    base.night = viewer.imageryLayers.addImageryProvider(gibs('VIIRS_Black_Marble', 'default', 8, 'png', 'Imagery: NASA Black Marble'));
    // Satellite picture and place names, as in Health Eye (Esri World Imagery and its reference layer).
    const esri = (path, credit) => new C.UrlTemplateImageryProvider({ url: `https://services.arcgisonline.com/ArcGIS/rest/services/${path}/MapServer/tile/{z}/{y}/{x}`, maximumLevel: 18, credit: new C.Credit(credit) });
    base.sat = viewer.imageryLayers.addImageryProvider(esri('World_Imagery', 'Imagery: Esri, Maxar, Earthstar Geographics'));
    base.names = viewer.imageryLayers.addImageryProvider(esri('Reference/World_Boundaries_and_Places', 'Place names: Esri'));
    base.day.show = false; base.night.show = false;
    viewer.cesiumWidget.screenSpaceEventHandler.removeInputAction(C.ScreenSpaceEventType.LEFT_DOUBLE_CLICK);
    viewer.scene.screenSpaceCameraController.minimumZoomDistance = 1500;
    stateLabels = viewer.entities.add(new C.Entity({ show: false }));
    OB.states.forEach(s => { const c = OB.centre[s]; if (c) viewer.entities.add({ parent: stateLabels, position: C.Cartesian3.fromDegrees(c[1], c[0], 4000), label: { text: s, font: '600 12px sans-serif', fillColor: C.Color.fromCssColorString('#e2e8f0'), outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE, distanceDisplayCondition: new C.DistanceDisplayCondition(3e5, 5.5e6) } }); });
    buildPoints();
    // controls
    const fill = (sel, vals, used) => { sel.innerHTML = '<option value="">All</option>' + vals.map((v, i) => (!used || used.has(i) ? `<option value="${i}">${esc(v)}</option>` : '')).join(''); };
    fill($('gGroup'), OB.groups);
    const fillDis = () => { const used = new Set(OB.rows.filter(r => st.group === '' || r[3] == st.group).map(r => r[2])); fill($('gDisease'), OB.diseases, used); st.disease = ''; };
    fillDis();
    $('gGroup').onchange = e => { st.group = e.target.value; fillDis(); refilter(); };
    $('gDisease').onchange = e => { st.disease = e.target.value; refilter(); };
    $('gLegend').onclick = e => { const b = e.target.closest('button'); if (!b) return; st.group = st.group === b.dataset.g ? '' : b.dataset.g; $('gGroup').value = st.group; fillDis(); refilter(); };
    $('gSlider').oninput = e => { cur = +e.target.value; redraw(); };
    $('gWin').onchange = e => { win = +e.target.value; redraw(); };
    $('gSpeed').onchange = e => { speed = +e.target.value; if (timer) play(true); };
    $('gPlay').onclick = () => play(!timer);
    $('gIdsp').onchange = e => { st.showIdsp = e.target.checked; redraw(); };
    $('gWho').onchange = e => { st.showWho = e.target.checked; if (whoPts) whoPts.show = st.showWho; render(); };
    $('gSky').onchange = e => setSky(e.target.value);
    $('gBase').onchange = e => setBase(e.target.value);
    $('gPanelBtn').onclick = () => $('gPanel').classList.toggle('shut');
    if (window.innerWidth < 760) $('gPanel').classList.add('shut');
    // find a place
    const places = new Map(); OB.rows.forEach(r => { if (r[14]) { const k = `${r[1]}, ${OB.states[r[0]] || ''}`; if (!places.has(k)) places.set(k, [r[12], r[13]]); } });
    $('gPlaces').innerHTML = [...places.keys()].sort().map(k => `<option value="${esc(k)}">`).join('');
    const go = () => {
      const v = $('gFind').value.trim().toLowerCase(); if (!v) return;
      const hit = [...places.entries()].find(([k]) => k.toLowerCase() === v) || [...places.entries()].find(([k]) => k.toLowerCase().startsWith(v));
      if (hit) placeCard(hit[0], hit[1][0], hit[1][1]); else card('<h3>Place not found</h3><p>Pick a district from the list as you type.</p>');
    };
    $('gGo').onclick = go; $('gFind').onkeydown = e => { if (e.key === 'Enter') go(); };
    $('gNear').onclick = () => { if (!navigator.geolocation) return card('<h3>Location is unavailable on this device</h3>'); navigator.geolocation.getCurrentPosition(p => placeCard('Around you', p.coords.latitude, p.coords.longitude), () => card('<h3>Location was not shared</h3><p>Type a district in the box instead.</p>')); };
    // tap a pin
    const h = new C.ScreenSpaceEventHandler(viewer.scene.canvas);
    h.setInputAction(ev => { const p = viewer.scene.pick(ev.position); if (!p) { $('gCard').hidden = true; return; } if (p.id && p.id.t === 'ob') obCard(p.id.i); else if (p.id && p.id.properties && p.id.properties.t && p.id.properties.t.getValue() === 'who') whoCard(p.id.properties.key.getValue()); }, C.ScreenSpaceEventType.LEFT_CLICK);
    $('gCard').addEventListener('click', e => { const a = e.target.closest('.gCause'); if (a && window.AtlasCauses) window.AtlasCauses(a.dataset.syn, a.dataset.state); });
    refilter();
    viewer.camera.setView({ destination: C.Cartesian3.fromDegrees(80, 20, 2.2e7) });
    viewer.camera.flyTo({ destination: C.Cartesian3.fromDegrees(80.5, 3.5, 3600000), orientation: { heading: 0, pitch: C.Math.toRadians(-62), roll: 0 }, duration: 3 });
    loadWho();
  }
  window.AtlasGlobe = { start, resize: () => { if (viewer) { viewer.resize(); render(); } } };
})();
