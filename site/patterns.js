// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// Patterns: where outbreaks start, what follows what, 17-year trends, ICMR virology labs, national programme numbers,
// mass gatherings, virus family trees (Nextstrain), and the monthly study queue.
(function () {
  const $ = id => document.getElementById(id);
  let A, C, viewer, OB, P = null, LABS = null, PROG = null, layers = {}, tagPts = null;
  const esc = s => A.esc(s);
  const load = async () => (P = P || await fetch('data/patterns_IND.json').then(r => r.json()));
  const clear = k => { if (layers[k]) { viewer.entities.remove(layers[k]); layers[k] = null; } A.render(); };
  const label = (text, color, max) => ({ text, font: '600 12px sans-serif', fillColor: C.Color.fromCssColorString(color || '#fff'), outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE,
    pixelOffset: new C.Cartesian2(0, -16), distanceDisplayCondition: new C.DistanceDisplayCondition(0, max || 6e6), disableDepthTestDistance: Number.POSITIVE_INFINITY });
  const list = h => { $('pList').innerHTML = h; };
  const STATE_ALIAS = { 'Dadra and Nagar Haveli and Daman and Diu': ['Dadra and Nagar Haveli and Daman and Diu', 'Dadra and Nagar Haveli', 'Daman and Diu'] };

  // ---------- 1. where outbreaks start ----------
  async function setting(v) {
    if (tagPts) { viewer.scene.primitives.remove(tagPts); tagPts = null; } list(''); A.render(); if (v === '') return;
    await load(); const [kind, k] = v.split(':'), idx = +k, name = (kind === 's' ? P.settings : P.sources)[idx];
    tagPts = viewer.scene.primitives.add(new C.PointPrimitiveCollection());
    let n = 0; const dis = {};
    Object.entries(P.tags).forEach(([i, t]) => { if (!(kind === 's' ? t[0] : t[1]).includes(idx)) return; const r = OB.rows[+i]; n++; dis[OB.diseases[r[2]]] = (dis[OB.diseases[r[2]]] || 0) + 1;
      if (r[12] != null) tagPts.add({ position: C.Cartesian3.fromDegrees(r[13] + (Math.random() - 0.5) * 0.15, r[12] + (Math.random() - 0.5) * 0.15, 1800), pixelSize: 7, color: C.Color.fromCssColorString('#fbbf24').withAlpha(0.85), outlineColor: C.Color.BLACK, outlineWidth: 1, disableDepthTestDistance: Number.POSITIVE_INFINITY }); });
    const top = Object.entries(dis).sort((a, b) => b[1] - a[1]).slice(0, 8);
    list(`<h4>${esc(name)}: ${n.toLocaleString()} outbreaks</h4>` + top.map(([d, c]) => `<a><b>${esc(d)}</b><span>${c}</span></a>`).join('') +
      `<p class="gSmall">Read from the investigation notes of ${P.with_notes.toLocaleString()} outbreaks by fixed keyword rules (listed in tools/build_patterns.py). A note can name more than one setting or source; many notes are short, so these are lower bounds.</p>`);
    A.render();
  }

  // ---------- 3. what follows what ----------
  async function follows() {
    await load();
    A.card(`<span class="gTag" style="background:#a78bfa;color:#111">What follows what</span><h3>Does one outbreak lead to another nearby?</h3>
      <p>For every outbreak, we counted whether a second disease was reported in the same district in the next 8 weeks, and compared that with the 8 weeks before. Looking both ways cancels out season and long-term trends.</p>
      <p><b>Result:</b> across ${P.follows_tested} disease pairs, none stands out once that is done: the strongest falls short of the bar for chance after so many comparisons (z about 3.4). The leading pairs, for further study:</p>
      <ol class="gBrief">${P.follows.slice(0, 8).map(f => `<li>${esc(f.a)} → ${esc(f.b)}: <b>${f.after}</b> after against ${f.before} before <span class="gSrc">z ${f.z}</span></li>`).join('')}</ol>
      <p class="gSmall">A null result is a result: outbreak reports of different diseases in a district rise and fall together with the season and with reporting effort, more than one disease triggering another.</p>`);
  }

  // ---------- 4. 17-year trends ----------
  async function trends() {
    await load(); const ys = P.years, spark = v => { const m = Math.max(...v, 1); return `<span class="pSpark">${v.map(x => `<i style="height:${Math.max(2, 22 * x / m)}px"></i>`).join('')}</span>`; };
    const rows = P.trends.filter(t => t.share_early > 0).sort((a, b) => b.change - a.change), newer = P.trends.filter(t => t.share_early === 0);
    A.card(`<span class="gTag" style="background:#34d399;color:#111">17-year trends</span><h3>Which diseases are taking a larger share of reports</h3>
      <p class="gSub">Share of all IDSP outbreak reports, 2010–13 against ${ys[ys.length - 4]}–${ys[ys.length - 1]}; bars show reports per year, ${ys[0]}–${ys[ys.length - 1]}</p>
      <table class="pTab"><tr><th>Disease</th><th>2010–13</th><th>Recent</th><th>Change</th><th>States a year</th><th></th></tr>
      ${rows.map(t => `<tr><td>${esc(t.d)}</td><td>${t.share_early}%</td><td>${t.share_late}%</td><td><b>${t.change >= 1 ? '×' + t.change : '÷' + (1 / t.change).toFixed(1)}</b></td><td>${t.states_early} → ${t.states_late}</td><td>${spark(t.by_year)}</td></tr>`).join('')}</table>
      ${newer.length ? `<p>Reported as their own category only in later years: ${newer.map(t => esc(t.d) + ' (from ' + t.first_year + ')').join(', ')}.</p>` : ''}
      <h4>Spread to new states since 2018</h4>${P.trends.filter(t => t.new_states_since_2018.length && t.share_early > 0).slice(0, 8).map(t => `<p><b>${esc(t.d)}</b>: ${t.new_states_since_2018.map(s => esc(s[0]) + ' ' + s[1]).join(', ')}</p>`).join('')}
      <p class="gSmall">A rising share can mean more disease, more testing, or a change in how reports are coded (for example hepatitis A and E, which were often reported as viral hepatitis in early years).</p>`);
  }

  // ---------- 5. ICMR virology labs ----------
  async function labs(on) {
    clear('lab'); if (!on) return;
    LABS = LABS || await fetch('data/vrdl_IND.json').then(r => r.json());
    const g = layers.lab = viewer.entities.add(new C.Entity()), col = { Regional: '#f472b6', State: '#c084fc', 'Medical college': '#a5b4fc' };
    LABS.forEach(l => viewer.entities.add({ parent: g, position: C.Cartesian3.fromDegrees(l.lon, l.lat, 2500), point: { pixelSize: l.level === 'Regional' ? 13 : l.level === 'State' ? 10 : 7, color: C.Color.fromCssColorString(col[l.level]), outlineColor: C.Color.WHITE, outlineWidth: 1.5, disableDepthTestDistance: Number.POSITIVE_INFINITY },
      label: label('Lab: ' + l.name.slice(0, 30), '#e9d5ff', 1.2e6), properties: { t: 'lab' } }));
    A.render();
  }
  function nearestLab(lat, lon) {
    if (!LABS) return '';
    const d = LABS.map(l => [A.km(lat, lon, l.lat, l.lon), l]).sort((a, b) => a[0] - b[0]).slice(0, 3);
    return `<h4>Nearest ICMR virology labs</h4>${d.map(([k, l]) => `<p>${esc(l.name)}, ${esc(l.city)} <span class="gSrc">${l.level} VRDL · ${Math.round(k)} km</span></p>`).join('')}<p class="gSrc">ICMR VRDL network, bulletin July–September 2025. Placed at the city.</p>`;
  }

  // ---------- 6. national programme numbers ----------
  async function programme() {
    PROG = PROG || await fetch('data/programme_IND.json').then(r => r.json());
    const tab = (name, p) => { const rows = Object.entries(p.rows).map(([s, v]) => [s, v]).sort((a, b) => (b[1][b[1].length - 2][0] || 0) - (a[1][a[1].length - 2][0] || 0)).slice(0, 12);
      return `<h4>${name} (${esc(p.source)})</h4><table class="pTab"><tr><th>State</th>${p.years.map(y => `<th>${y}</th>`).join('')}</tr>${rows.map(([s, v]) => `<tr><td>${esc(s)}</td>${v.map(x => `<td>${x[0] == null ? '–' : x[0].toLocaleString()}${x[1] ? ' <span class="gSrc">' + x[1] + '†</span>' : ''}</td>`).join('')}</tr>`).join('')}</table>`; };
    A.card(`<span class="gTag" style="background:#60a5fa;color:#111">National programme numbers</span><h3>Cases counted by the national programmes</h3>
      <p>Outbreak reports show clusters; these are every case the programmes counted. Top 12 states by the latest full year; † deaths.</p>${tab('Dengue cases', PROG.dengue)}${tab('Malaria cases', PROG.malaria)}
      <p class="gSmall">Each year's state figures were checked to add up to the published India total. 2025 dengue figures are provisional; West Bengal reported none for 2025.</p>`);
  }
  function programmeFor(state) {
    if (!PROG) return '';
    const names = STATE_ALIAS[state] || [state], d = names.map(n => PROG.dengue.rows[n]).filter(Boolean), m = PROG.malaria.rows[state];
    if (!d.length && !m) return '';
    const sum = (arr, i) => arr.reduce((a, v) => a + (v[i][0] || 0), 0);
    return `<h4>Programme counts in ${esc(state)}</h4>${d.length ? `<p>Dengue cases: ${PROG.dengue.years.map((y, i) => `${y} <b>${sum(d, i).toLocaleString()}</b>`).join(' · ')}</p>` : ''}${m ? `<p>Malaria cases: ${PROG.malaria.years.map((y, i) => `${y} <b>${m[i][0].toLocaleString()}</b>`).join(' · ')}</p>` : ''}<p class="gSrc">NCVBDC</p>`;
  }

  // ---------- 7. mass gatherings ----------
  async function gatherings(on) {
    clear('gat'); list(''); if (!on) return;
    await load(); const g = layers.gat = viewer.entities.add(new C.Entity());
    P.gatherings.forEach(e => viewer.entities.add({ parent: g, position: C.Cartesian3.fromDegrees(e.lon, e.lat, 3000), ellipse: { semiMajorAxis: 100000, semiMinorAxis: 100000, height: 1500, fill: false, outline: true, outlineColor: C.Color.fromCssColorString('#fde047') }, label: label('Kumbh: ' + e.name.split(' ')[0], '#fef08a', 7e6) }));
    list(`<h4>Kumbh Melas and outbreaks within 100 km</h4>` + P.gatherings.map(e => `<a><b>${esc(e.name)}</b> ${e.start.slice(0, 4)}<span>${e.during} reported · usual ${e.usual}</span><br><span class="gSrc">${e.top.map(t => esc(t[0]) + ' ' + t[1]).join(', ') || 'none'}</span></a>`).join('') +
      `<p class="gSmall">Outbreaks reported within 100 km from the start of each Mela to 4 weeks after its end, against the average for the same weeks in other years. Only Nashik 2015 was clearly above the usual. Dates: ${P.gatherings.map(e => esc(e.source)).join('; ')}.</p>`);
    A.render();
  }

  // ---------- 8. virus family trees ----------
  const NEXT = { 'Dengue': 'dengue/all/genome', 'Measles': 'measles/genome', 'Mpox': 'mpox/all-clades', 'COVID-19': 'ncov/open/asia/6m', 'Nipah virus disease': 'nipah', 'Rabies or animal bite': 'rabies', 'Zika': 'zika', 'Influenza': 'avian-flu/h5n1/ha/2y' };
  const treeLink = d => NEXT[d] ? `<p><a href="https://nextstrain.org/${NEXT[d]}" target="_blank" rel="noopener">Virus family tree for ${esc(d)}</a> <span class="gSrc">Nextstrain, open genomes worldwide</span></p>` : '';

  // add tree links, programme counts and nearest labs to every new card (a hidden marker shows it was done)
  function decorate() {
    const c = $('gCard'); if (!c || c.querySelector('[data-p]')) return;
    const mark = document.createElement('i'); mark.dataset.p = 1; mark.hidden = true; c.appendChild(mark);
    const h = c.querySelector('h3'), sub = c.querySelector('.gSub'); if (!h) return;
    let extra = NEXT[h.textContent] ? treeLink(h.textContent) : '';
    const place = /Within 75 km/i.test(c.innerText);
    if (place || (sub && sub.textContent.includes(','))) {
      const txt = place ? h.textContent : sub.textContent, state = txt.split(',').pop().trim().split(' · ')[0];
      extra += programmeFor(state);
      const first = txt.split(',')[0].trim(), m = OB.rows.find(r => r[14] && r[1] === first);
      if (m) extra += nearestLab(m[12], m[13]);
    }
    if (extra) { const d = document.createElement('div'); d.innerHTML = extra; c.insertBefore(d, mark); }
  }

  function init() {
    A = window.AtlasAPI; C = A.C; viewer = A.viewer; OB = A.OB;
    new MutationObserver(decorate).observe($('gCard'), { childList: true });
    load().then(() => { $('pTag').innerHTML = '<option value="">Where outbreaks start: none</option>' + P.settings.map((s, i) => `<option value="s:${i}">Setting: ${esc(s)} (${P.count_settings[s] || 0})</option>`).join('') + P.sources.map((s, i) => `<option value="o:${i}">Source: ${esc(s)} (${P.count_sources[s] || 0})</option>`).join(''); });
    fetch('data/vrdl_IND.json').then(r => r.json()).then(j => { LABS = j; }); fetch('data/programme_IND.json').then(r => r.json()).then(j => { PROG = j; });
    $('pTag').onchange = e => setting(e.target.value);
    $('pLabs').onchange = e => labs(e.target.checked);
    $('pGat').onchange = e => gatherings(e.target.checked);
    $('pFollow').onclick = follows; $('pTrend').onclick = trends; $('pProg').onclick = programme;
  }
  if (window.AtlasAPI) init(); else document.addEventListener('atlas-ready', init, { once: true });
})();
