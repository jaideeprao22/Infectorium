// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// ReliefWeb (UN OCHA): every humanitarian crisis on current or alert worldwide, India's crises with the IDSP outbreaks that
// followed each flood and cyclone, the latest reports on India, and outbreak reports worldwide. Refreshed every 6 hours by
// .github/workflows/reliefweb.yml (tools/fetch_reliefweb.py); the site reads the saved file.
(function () {
  const $ = id => document.getElementById(id);
  let A, C, viewer, OB, RW = null, layer = null, byCountry = {}, DAY = null, LAST = 0;
  const esc = s => A.esc(s);
  const COL = { Epidemic: '#ef4444', Flood: '#3b82f6', 'Flash Flood': '#60a5fa', Drought: '#d97706', Earthquake: '#a8a29e', 'Tropical Cyclone': '#8b5cf6',
    'Land Slide': '#a16207', 'Wild Fire': '#f97316', 'Cold Wave': '#67e8f9', 'Heat Wave': '#fb7185', 'Volcano': '#dc2626', 'Complex Emergency': '#e879f9' };
  const col = t => COL[t] || '#14b8a6';
  const load = async () => (RW = RW || await fetch('data/reliefweb.json').then(r => r.json()));
  const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;
  const SRC = () => `<p class="gSrc">ReliefWeb, UN OCHA (reliefweb.int). Read ${esc(RW.updated.replace('T', ' ').replace('Z', ' UTC'))}; refreshed every 6 hours.</p>`;
  const tag = (t) => `<span class="gTag" style="background:${col(t)};color:#111">${esc(t || 'Crisis')}</span>`;

  // ---------- worldwide crises layer ----------
  async function layerOn(on) {
    if (layer) { viewer.entities.remove(layer); layer = null; } A.render(); if (!on) return;
    await load(); byCountry = {};
    RW.world_current.forEach(d => (d.countries.length ? d.countries : [[d.country, d.lat, d.lon]]).forEach(([n, lat, lon]) => {
      if (lat == null || lon == null) return; (byCountry[n] = byCountry[n] || { lat, lon, list: [] }).list.push(d); }));
    layer = viewer.entities.add(new C.Entity());
    Object.entries(byCountry).forEach(([n, g]) => {
      const top = g.list.find(d => d.type === 'Epidemic') || g.list[0];
      viewer.entities.add({ parent: layer, position: C.Cartesian3.fromDegrees(g.lon + 0.6, g.lat - 0.6, 3000),
        point: { pixelSize: 10 + Math.min(6, 2 * (g.list.length - 1)), color: C.Color.fromCssColorString(col(top.type)), outlineColor: C.Color.fromCssColorString('#fbbf24'), outlineWidth: 2.5, disableDepthTestDistance: Number.POSITIVE_INFINITY },
        label: { text: (g.list.length > 1 ? `${n}: ${g.list.length} crises` : top.name.replace(/^[^:]+:\s*/, '')).slice(0, 36), font: '600 11px sans-serif', fillColor: C.Color.fromCssColorString('#fde68a'), outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE,
          pixelOffset: new C.Cartesian2(0, 16), distanceDisplayCondition: new C.DistanceDisplayCondition(0, 1.4e7), disableDepthTestDistance: Number.POSITIVE_INFINITY },
        properties: { t: 'rw', k: n } });
    });
    A.render();
  }

  function countryCard(n) {
    const g = byCountry[n]; if (!g) return;
    const reps = RW.epidemic_reports.filter(r => r.country === n).slice(0, 6), crisisNames = new Set(g.list.map(d => d.name));
    const more = RW.epidemic_reports.filter(r => r.country !== n && r.disasters.some(x => crisisNames.has(x))).slice(0, 4);
    A.card(`${tag(g.list[0].type)}<h3>${esc(n)}: ${g.list.length} crisis${g.list.length > 1 ? 'es' : ''} now</h3><p class="gSub">Humanitarian crises ReliefWeb lists as ongoing or on alert</p>
      ${g.list.map(d => `<p><b style="color:${col(d.type)}">${esc(d.type)}</b> · ${link(d.url, d.name)}<br><span class="gSrc">since ${esc(d.date)}${d.glide ? ' · GLIDE ' + esc(d.glide) : ''}${d.countries.length > 1 ? ' · ' + d.countries.length + ' countries' : ''}</span></p>`).join('')}
      ${reps.length || more.length ? `<h4>Latest outbreak reports</h4>${reps.concat(more).map(r => `<p>${link(r.url, r.title)} <span class="gSrc">${esc(r.date)} · ${esc(r.source)}</span></p>`).join('')}` : ''}
      ${n === 'India' ? '<p><button type="button" class="gInline" id="rwIndia2">India: crises since 2009 and the outbreaks after them</button></p>' : ''}${SRC()}`);
    const b = $('rwIndia2'); if (b) b.onclick = india;
  }

  // ---------- India: crises and the IDSP outbreaks that followed ----------
  const GROUPS = () => { const g = OB.groups, idx = n => g.indexOf(n);
    return { water: ['Diarrhoeal and foodborne', 'Enteric fever', 'Viral hepatitis'].map(idx).filter(i => i >= 0), vector: [idx('Vector-borne')].filter(i => i >= 0) }; };
  function days() {
    if (DAY) return DAY;
    DAY = new Int32Array(OB.rows.length); OB.rows.forEach((r, i) => { const t = Date.parse(r[6]); DAY[i] = isNaN(t) ? -1 : Math.floor(t / 864e5); if (DAY[i] > LAST) LAST = DAY[i]; });
    return DAY;
  }
  function count(from, to, set) { const D = days(); let n = 0; for (let i = 0; i < D.length; i++) if (D[i] >= from && D[i] < to && (!set || set.includes(OB.rows[i][3]))) n++; return n; }
  function followed(ev) {
    const d0 = Math.floor(Date.parse(ev.date) / 864e5), W = 56, G = GROUPS(), first = Math.floor(Date.parse('2009-01-01') / 864e5);
    days(); if (isNaN(d0) || d0 < first || d0 + W + 112 > LAST) return null;
    const res = {};
    [['all', null], ['water', G.water], ['vector', G.vector]].forEach(([k, set]) => {
      const obs = count(d0, d0 + W, set), base = [];
      [-2, -1, 1, 2].forEach(dy => { const s = d0 + Math.round(dy * 365.25); if (s >= first && s + W <= LAST) base.push(count(s, s + W, set)); });
      res[k] = { obs, base: base.length ? base.reduce((a, b) => a + b, 0) / base.length : null };
    });
    return res;
  }
  async function india() {
    await load();
    const now = RW.world_current.filter(d => d.countries.some(c => c[0] === 'India'));
    const since = RW.india_disasters.filter(d => d.date >= '2009'), types = {};
    since.forEach(d => { types[d.type] = (types[d.type] || 0) + 1; });
    const ev = since.filter(d => /Flood|Cyclone|Land Slide|Storm/.test(d.type)).map(d => ({ d, f: followed(d) })).filter(x => x.f);
    const r = (o, b) => b ? (o / b) : null, fmt = x => x == null ? '–' : (x >= 1 ? '×' + x.toFixed(2) : '÷' + (1 / x).toFixed(2));
    const pool = k => { const o = ev.reduce((a, x) => a + x.f[k].obs, 0), b = ev.reduce((a, x) => a + (x.f[k].base || 0), 0); return { o, b, x: r(o, b) }; };
    const P = { all: pool('all'), water: pool('water'), vector: pool('vector') };
    A.card(`<span class="gTag" style="background:#fbbf24;color:#111">ReliefWeb · India</span><h3>India's humanitarian crises and the outbreaks after them</h3>
      <p class="gSub">${since.length} crises recorded by ReliefWeb since 2009; ${now.length} ongoing now</p>
      ${now.length ? `<h4>Ongoing now</h4>${now.map(d => `<p><b style="color:${col(d.type)}">${esc(d.type)}</b> · ${link(d.url, d.name)} <span class="gSrc">since ${esc(d.date)}</span></p>`).join('')}` : ''}
      <h4>Crises since 2009, by type</h4><p>${Object.entries(types).sort((a, b) => b[1] - a[1]).map(([t, c]) => `<b style="color:${col(t)}">${esc(t)}</b> ${c}`).join(' · ')}</p>
      <h4>Outbreaks reported to IDSP in the 8 weeks after each flood or cyclone</h4>
      <p>Each event is compared with the same 8 calendar weeks two years before and after, which cancels out season and the long-term rise in reporting. Pooled over ${ev.length} events: all outbreaks <b>${fmt(P.all.x)}</b>, water and food-borne <b>${fmt(P.water.x)}</b>, vector-borne <b>${fmt(P.vector.x)}</b> against the usual for those weeks.</p>
      <table class="pTab"><tr><th>Event</th><th>Date</th><th>All</th><th>Usual</th><th>Water and food</th><th>Vector</th></tr>
      ${ev.map(({ d, f }) => `<tr><td>${link(d.url, d.name.replace(/^India:\s*/, ''))}</td><td>${esc(d.date)}</td><td><b>${f.all.obs}</b></td><td>${f.all.base == null ? '–' : f.all.base.toFixed(0)}</td><td>${f.water.obs} <span class="gSrc">${fmt(r(f.water.obs, f.water.base))}</span></td><td>${f.vector.obs} <span class="gSrc">${fmt(r(f.vector.obs, f.vector.base))}</span></td></tr>`).join('')}</table>
      <p class="gSmall">National counts: ReliefWeb names the country, not the districts, for most events. Events from the 16 weeks before the latest IDSP report are left out, because late reports are still arriving for them. A rise can come from more disease or from more testing and reporting after a disaster; both matter for planning.</p>
      <h4>Latest reports on India</h4>${RW.india_reports.slice(0, 15).map(x => `<p>${link(x.url, x.title)} <span class="gSrc">${esc(x.date)} · ${esc(x.source)} · ${esc(x.format)}</span></p>`).join('')}${SRC()}`);
  }

  // ---------- outbreak reports worldwide ----------
  async function outbreaks() {
    await load(); const by = {};
    RW.epidemic_reports.forEach(x => { by[x.country || 'World'] = (by[x.country || 'World'] || 0) + 1; });
    A.card(`<span class="gTag" style="background:#ef4444;color:#111">ReliefWeb · Outbreaks</span><h3>Outbreak reports worldwide</h3>
      <p class="gSub">The latest ${RW.epidemic_reports.length} reports whose titles name an outbreak or an infectious disease</p>
      <p>${Object.entries(by).sort((a, b) => b[1] - a[1]).slice(0, 12).map(([c, n]) => `<b>${esc(c)}</b> ${n}`).join(' · ')}</p>
      ${RW.epidemic_reports.slice(0, 40).map(x => `<p>${link(x.url, x.title)} <span class="gSrc">${esc(x.date)} · ${esc(x.country)} · ${esc(x.source)}</span></p>`).join('')}${SRC()}`);
  }

  function init() {
    A = window.AtlasAPI; C = A.C; viewer = A.viewer; OB = A.OB;
    load().then(() => {
      if ($('rwOn').checked) layerOn(true);
      $('rwList').innerHTML = RW.epidemic_reports.slice(0, 6).map(x => `<a href="${esc(x.url)}" target="_blank" rel="noopener"><b>${esc(x.date)}</b> ${esc(x.title)}</a>`).join('') + '<p class="gSrc">ReliefWeb outbreak reports, every 6 hours</p>';
      window.__TICKX = RW.epidemic_reports.slice(0, 8).map(x => ({ src: 'ReliefWeb', url: x.url, date: x.date, title: x.title }));
    }).catch(() => { $('rwList').innerHTML = '<p class="gSmall">ReliefWeb feed unavailable just now.</p>'; });
    $('rwOn').onchange = e => layerOn(e.target.checked);
    $('rwIndia').onclick = india; $('rwOut').onclick = outbreaks;
    new C.ScreenSpaceEventHandler(viewer.scene.canvas).setInputAction(ev => {
      const p = viewer.scene.pick(ev.position);
      if (p && p.id && p.id.properties && p.id.properties.t && p.id.properties.t.getValue() === 'rw') countryCard(p.id.properties.k.getValue());
    }, C.ScreenSpaceEventType.LEFT_CLICK);
  }
  if (window.AtlasAPI) init(); else document.addEventListener('atlas-ready', init, { once: true });
})();
