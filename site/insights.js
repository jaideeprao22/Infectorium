// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// Insights: unusual outbreaks, silent districts, reporting delay, rates per population, NFHS-5 layers,
// dengue mosquito weather, air quality, WHO notices since 2004, quiz, share links, video recording, district report.
(function () {
  const $ = id => document.getElementById(id);
  let A, C, viewer, OB, IN = null, layers = {}, whoAll = null, whoEnt = null, whoTick = null;
  const load = async () => (IN = IN || await fetch('data/insights_IND.json').then(r => r.json()));
  const clear = k => { if (layers[k]) { viewer.entities.remove(layers[k]); layers[k] = null; } A.render(); };
  const group = k => (layers[k] = viewer.entities.add(new C.Entity()));
  const pin = (parent, lat, lon, opt) => viewer.entities.add(Object.assign({ parent, position: C.Cartesian3.fromDegrees(lon, lat, opt.h || 2500) }, opt.e));
  const label = (text, color, max) => ({ text, font: '600 12px sans-serif', fillColor: C.Color.fromCssColorString(color || '#fff'), outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE,
    pixelOffset: new C.Cartesian2(0, -16), distanceDisplayCondition: new C.DistanceDisplayCondition(0, max || 6e6), disableDepthTestDistance: Number.POSITIVE_INFINITY });
  const ramp = t => C.Color.fromHsl(0.33 * (1 - Math.max(0, Math.min(1, t))), 0.95, 0.5, 0.9); // green to red
  const list = html => { $('iList').innerHTML = html; };
  const esc = s => A.esc(s);

  // ---------- 1. unusual in the latest reports ----------
  async function unusual(on) {
    clear('unu'); list(''); if (!on) return;
    await load(); const g = group('unu');
    IN.unusual.forEach(u => { const r = OB.rows[u.i]; if (r[12] == null) return;
      pin(g, r[12], r[13], { e: { point: { pixelSize: 15, color: C.Color.fromCssColorString('#f43f5e'), outlineColor: C.Color.WHITE, outlineWidth: 2, disableDepthTestDistance: Number.POSITIVE_INFINITY }, label: label('! ' + OB.diseases[r[2]], '#fecdd3', 4e6), properties: { t: 'unu', i: u.i } } }); });
    list(`<h4>Unusual in the reports up to ${esc(IN.last_report)}</h4>` + IN.unusual.slice(0, 40).map((u, k) => { const r = OB.rows[u.i];
      return `<a data-u="${k}"><b>${esc(OB.diseases[r[2]])}</b> · ${esc(r[1])}, ${esc(OB.states[r[0]])}<br><span class="gSrc">${esc(u.why.join('; '))}</span></a>`; }).join('') +
      `<p class="gSmall">${IN.unusual.length} outbreaks in the latest 12 report weeks are the first of their disease in their district or state since 2009, fall in a month with under 3% of that state's past outbreaks of the disease, or are larger than 99% of past outbreaks of it.</p>`);
    $('iList').onclick = e => { const a = e.target.closest('a[data-u]'); if (!a) return; const u = IN.unusual[+a.dataset.u], r = OB.rows[u.i];
      A.card(`<span class="gTag" style="background:#f43f5e">Unusual</span><h3>${esc(OB.diseases[r[2]])}</h3><p class="gSub">${esc(r[1])}, ${esc(OB.states[r[0]])} · reported ${r[7]} week ${r[8]}</p><p>${r[4] != null ? '<b>' + r[4] + '</b> cases' : ''}${r[5] ? ' · <b>' + r[5] + '</b> deaths' : ''}</p><ul>${u.why.map(w => '<li>' + esc(w) + '</li>').join('')}</ul><p><a href="${esc(OB.reports[r[10]])}" target="_blank" rel="noopener">Government report</a></p>`);
      if (r[12] != null) A.fly(r[12], r[13], 700000); };
  }

  // ---------- 2. districts that stopped reporting ----------
  async function silent(on) {
    clear('sil'); list(''); if (!on) return;
    await load(); const g = group('sil');
    IN.silent.forEach(o => pin(g, o.lat, o.lon, { e: { ellipse: { semiMajorAxis: 38000, semiMinorAxis: 38000, height: 1500, fill: false, outline: true, outlineColor: C.Color.fromCssColorString('#94a3b8') }, label: label(`${o.n}: silent since ${o.last}`, '#cbd5e1', 5e6) } }));
    list(`<h4>Districts that stopped reporting</h4>` + IN.silent.map(o => `<a><b>${esc(o.n)}</b>, ${esc(o.s)}<span>${o.early} reports to 2018 · last ${o.last}</span></a>`).join('') +
      `<p class="gSmall">Districts with 10 or more outbreak reports in 2009–2018, none from ${+IN.last_report.slice(0, 4) - 3} onward, and no report from any place within about 60 km since then (so a renamed or split district is left out). Silence can mean fewer outbreaks or fewer reports.</p>`);
  }

  // ---------- 3. reporting delay ----------
  async function delay() {
    await load(); const d = IN.delay, mx = Math.max(...d.by_year.map(y => y.median), 1);
    A.card(`<span class="gTag" style="background:#f2c14e;color:#111">Reporting delay</span><h3>Days from outbreak start to report</h3>
      <p>Median over ${d.n.toLocaleString()} outbreaks with both dates in the IDSP reports.</p>
      <h4>By year</h4><div class="gBars">${d.by_year.map(y => `<div title="${y.y}: ${y.median} days (${y.n})"><i style="height:${Math.max(4, 100 * y.median / mx)}%"></i><span>${String(y.y).slice(2)}</span></div>`).join('')}</div>
      <h4>Slowest states</h4><ol class="gBrief">${d.by_state.slice(0, 10).map(s => `<li>${esc(s.s)}: <b>${s.median}</b> days <span class="gSrc">${s.n} outbreaks</span></li>`).join('')}</ol>
      <p class="gSmall">This is the time from the first case to the date the district reported to IDSP. The weekly bulletin is published later, about 10 weeks after on recent reports.</p>`);
  }

  // ---------- 4. outbreaks per 100,000 people ----------
  async function rates(on) {
    clear('rate'); list(''); if (!on) return;
    await load(); const g = group('rate'), mx = IN.rates[Math.floor(IN.rates.length * 0.02)].ob100k10y;
    IN.rates.forEach(o => { const t = Math.min(1, o.ob100k10y / mx), h = 20000 + 380000 * t;
      viewer.entities.add({ parent: g, position: C.Cartesian3.fromDegrees(o.lon, o.lat, h / 2), cylinder: { length: h, topRadius: 7000, bottomRadius: 7000, material: ramp(t) }, properties: { t: 'rate', n: o.n } }); });
    list(`<h4>Outbreaks per 100,000 people per 10 years</h4>` + IN.rates.slice(0, 20).map(o => `<a><b>${esc(o.n)}</b>, ${esc(o.s)}<span>${o.ob100k10y} · ${o.ob} outbreaks</span></a>`).join('') +
      `<p class="gSmall">Outbreak reports since 2009 divided by the Census 2011 population of ${IN.notes.census_matched} of ${IN.notes.census_districts} census districts matched by name. Small districts that report well rise to the top: read it with the silent-districts layer.</p>`);
    A.render();
  }

  // ---------- 5. NFHS-5 survey layers ----------
  const NF = { vacc: ['Children 12–23 months fully vaccinated', 1], water: ['Households with improved drinking water', 1], sanit: ['Households with improved sanitation', 1], diarr: ['Children with diarrhoea in the last 2 weeks', -1], stunt: ['Children under 5 who are stunted', -1] };
  async function nfhs(k) {
    clear('nf'); list(''); if (!NF[k]) return;
    await load(); const g = group('nf'), v = IN.nfhs.filter(o => o[k] != null), lo = Math.min(...v.map(o => o[k])), hi = Math.max(...v.map(o => o[k]));
    v.forEach(o => { const t = (o[k] - lo) / (hi - lo || 1), bad = NF[k][1] > 0 ? 1 - t : t;
      pin(g, o.lat, o.lon, { h: 2000, e: { point: { pixelSize: o.level === 'district' ? 12 : 7, color: ramp(bad), outlineColor: C.Color.BLACK.withAlpha(0.5), outlineWidth: 1, disableDepthTestDistance: Number.POSITIVE_INFINITY }, label: label(`${o[k]}%`, '#fff', 1.2e6) } }); });
    const worst = v.slice().sort((a, b) => (NF[k][1] > 0 ? a[k] - b[k] : b[k] - a[k])).filter(o => o.level === 'district').slice(0, 15);
    list(`<h4>${esc(NF[k][0])} (NFHS-5, 2019–21)</h4>` + worst.map(o => `<a><b>${esc(o.n)}</b>, ${esc(o.s)}<span>${o[k]}%</span></a>`).join('') +
      `<p class="gSmall">Large dots: district values (${IN.notes.nfhs_district_level} districts, NFHS-5 phase 1). Small dots: the state value. Red is the worse end. Source: NFHS-5 fact sheets via github.com/pratapvardhan/NFHS-5 (CC BY 4.0).</p>`);
    A.render();
  }

  // ---------- districts for live layers ----------
  const places = () => { const m = new Map(); OB.rows.forEach(r => { if (r[14]) { const k = r[12].toFixed(2) + ',' + r[13].toFixed(2); if (!m.has(k)) m.set(k, { n: r[1], s: OB.states[r[0]], lat: r[12], lon: r[13] }); } }); return [...m.values()]; };
  async function batched(base, pts, pick) {
    for (let k = 0; k < pts.length; k += 50) {
      const p = pts.slice(k, k + 50);
      try { const j = await fetch(`${base}&latitude=${p.map(o => o.lat.toFixed(2)).join(',')}&longitude=${p.map(o => o.lon.toFixed(2)).join(',')}`).then(r => r.json());
        (Array.isArray(j) ? j : [j]).forEach((d, q) => { p[q].v = pick(d); }); } catch (e) { /* skip this batch */ }
    }
    return pts.filter(o => o.v != null);
  }

  // ---------- 6. dengue mosquito weather (Mordecai et al. 2017, Aedes aegypti: zero below 17.8 °C and above 34.6 °C, peak near 29 °C) ----------
  const suit = T => { if (T <= 17.8 || T >= 34.6) return 0; const f = x => x * (x - 17.8) * Math.sqrt(34.6 - x); return f(T) / f(29.0) > 1 ? 1 : f(T) / f(29.0); };
  async function mosq(on) {
    clear('mos'); list(''); if (!on) return;
    list('<p class="gSmall">Reading temperatures for each district…</p>');
    const pts = await batched('https://api.open-meteo.com/v1/forecast?daily=temperature_2m_mean&forecast_days=7&timezone=auto', places(), d => { const t = (d.daily && d.daily.temperature_2m_mean || []).filter(x => x != null); return t.length ? t.reduce((a, b) => a + b, 0) / t.length : null; });
    if (!$('iMosq').checked) return;
    const g = group('mos'); pts.forEach(o => { o.s2 = suit(o.v); pin(g, o.lat, o.lon, { h: 1800, e: { point: { pixelSize: 6 + 10 * o.s2, color: ramp(o.s2), disableDepthTestDistance: Number.POSITIVE_INFINITY } } }); });
    const top = pts.slice().sort((a, b) => b.s2 - a.s2).slice(0, 15);
    list(`<h4>Dengue mosquito weather, next 7 days</h4>` + top.map(o => `<a><b>${esc(o.n)}</b>, ${esc(o.s)}<span>${Math.round(o.s2 * 100)}% · ${o.v.toFixed(1)}°C</span></a>`).join('') +
      `<p class="gSmall">Temperature suitability for dengue transmission by Aedes aegypti, from the thermal response in Mordecai et al., PLoS Negl Trop Dis 2017 (doi 10.1371/journal.pntd.0005568): zero below about 18 °C and above about 35 °C, highest near 29 °C. Mean temperature over the next 7 days, Open-Meteo. Rain and breeding sites also matter and are left out here.</p>`);
    A.render();
  }

  // ---------- 7. air quality ----------
  async function air(on) {
    clear('air'); list(''); if (!on) return;
    list('<p class="gSmall">Reading air quality for each district…</p>');
    const pts = await batched('https://air-quality-api.open-meteo.com/v1/air-quality?current=pm2_5', places(), d => d.current && d.current.pm2_5);
    if (!$('iAir').checked) return;
    const g = group('air'); pts.forEach(o => pin(g, o.lat, o.lon, { h: 1800, e: { point: { pixelSize: 6 + Math.min(14, o.v / 15), color: ramp(Math.min(1, o.v / 150)), disableDepthTestDistance: Number.POSITIVE_INFINITY } } }));
    const top = pts.slice().sort((a, b) => b.v - a.v).slice(0, 15);
    list(`<h4>PM2.5 now (µg/m³)</h4>` + top.map(o => `<a><b>${esc(o.n)}</b>, ${esc(o.s)}<span>${Math.round(o.v)}</span></a>`).join('') +
      '<p class="gSmall">Modelled current PM2.5 from Open-Meteo (CAMS). The WHO 24-hour guideline is 15 µg/m³; India’s standard is 60.</p>');
    A.render();
  }

  // ---------- 10. WHO outbreak notices since 2004, following the time slider ----------
  async function world(on) {
    if (whoEnt) { viewer.entities.remove(whoEnt); whoEnt = null; } clearInterval(whoTick); A.render(); if (!on) return;
    if (!whoAll) {
      list('<p class="gSmall">Reading all WHO notices since 2004…</p>'); whoAll = [];
      for (let skip = 0; skip < 4000; skip += 1000) {
        const j = await fetch(`https://www.who.int/api/news/diseaseoutbreaknews?$orderby=PublicationDate%20asc&$top=1000&$skip=${skip}&$select=Title,PublicationDate,ItemDefaultUrl`).then(r => r.json()).catch(() => ({ value: [] }));
        whoAll = whoAll.concat(j.value || []); if (!(j.value || []).length) break;
      }
      const cj = await fetch('data/countries.json').then(r => r.json()), names = Object.keys(cj).sort((a, b) => b.length - a.length);
      whoAll = whoAll.map(v => { const t = ' ' + String(v.Title || '').toLowerCase() + ' ', hit = names.find(n => t.includes(' ' + n + ' ') || t.includes(' ' + n + ',') || t.includes(' ' + n + '-'));
        return hit ? { y: +String(v.PublicationDate).slice(0, 4), d: String(v.PublicationDate).slice(0, 10), title: String(v.Title || '').replace(/<[^>]+>/g, ''), c: cj[hit], url: v.ItemDefaultUrl ? 'https://www.who.int/emergencies/disease-outbreak-news/item' + v.ItemDefaultUrl : '' } : null; }).filter(Boolean);
      list(`<p class="gSmall">${whoAll.length.toLocaleString()} WHO notices placed by country. Move or play the time slider to see the notices of that year.</p>`);
    }
    let shown = -1;
    const draw = () => { const y = Math.floor(A.weeks[A.cur] / 100); if (y === shown) return; shown = y;
      if (whoEnt) viewer.entities.remove(whoEnt); whoEnt = viewer.entities.add(new C.Entity());
      const seen = {}; whoAll.filter(v => v.y === y).forEach(v => { const k = v.c.join(); seen[k] = (seen[k] || 0) + 1;
        viewer.entities.add({ parent: whoEnt, position: C.Cartesian3.fromDegrees(v.c[1] + (seen[k] - 1) * 0.6, v.c[0], 3000), point: { pixelSize: 9, color: C.Color.fromCssColorString('#38bdf8').withAlpha(0.9), outlineColor: C.Color.WHITE, outlineWidth: 1 },
          label: seen[k] === 1 ? label(v.title.split(/\s*[-–—,]\s*/)[0].slice(0, 28), '#bae6fd', 2.5e7) : undefined }); });
      A.render(); };
    draw(); whoTick = setInterval(draw, 400);
  }

  // ---------- 9a. quiz from real reports ----------
  function quiz() {
    const pool = OB.rows.map((r, i) => i).filter(i => OB.rows[i][4] >= 10 && OB.rows[i][14]);
    const i = pool[Math.floor(Math.random() * pool.length)], r = OB.rows[i];
    const same = [...new Set(OB.rows.filter(x => x[3] !== r[3]).map(x => x[2]))].sort(() => Math.random() - 0.5).slice(0, 2);
    const near = [...new Set(OB.rows.filter(x => x[3] === r[3] && x[2] !== r[2]).map(x => x[2]))].sort(() => Math.random() - 0.5).slice(0, 1);
    const opts = [r[2], ...near, ...same].slice(0, 4).sort(() => Math.random() - 0.5);
    const mon = A.MONTHS[A.rowMonth(r)];
    A.card(`<span class="gTag" style="background:#c084fc">Outbreak quiz</span><h3>Which disease was this?</h3>
      <p>${esc(r[1])}, ${esc(OB.states[r[0]])} · ${mon} ${r[7]} · <b>${r[4]}</b> cases${r[5] ? ', <b>' + r[5] + '</b> deaths' : ''}${r[9] ? '<br>Laboratory: ' + esc(r[9].replace(new RegExp(OB.diseases[r[2]], 'ig'), '…')) : ''}</p>
      <div class="gBtns" id="qOpts">${opts.map(o => `<button type="button" data-o="${o}">${esc(OB.diseases[o])}</button>`).join('')}</div><p id="qOut"></p>
      <div class="gBtns"><button type="button" id="qNext">Next question</button></div>`);
    $('qOpts').onclick = e => { const b = e.target.closest('button'); if (!b) return; const ok = +b.dataset.o === r[2];
      $('qOut').innerHTML = (ok ? '<b>Right.</b> ' : `<b>It was ${esc(OB.diseases[r[2]])}.</b> `) + `<a href="${esc(OB.reports[r[10]])}" target="_blank" rel="noopener">Read the report</a>`; };
    $('qNext').onclick = quiz;
  }

  // ---------- 9b. share link ----------
  function share() {
    const c = C.Cartographic.fromCartesian(viewer.camera.position);
    const q = new URLSearchParams({ g: A.st.group, d: A.st.disease, k: A.cur, w: A.win, lat: C.Math.toDegrees(c.latitude).toFixed(3), lon: C.Math.toDegrees(c.longitude).toFixed(3), h: Math.round(c.height) });
    const url = location.origin + location.pathname + '#map?' + q.toString();
    navigator.clipboard.writeText(url).then(() => { $('iShare').textContent = 'Link copied'; setTimeout(() => { $('iShare').textContent = 'Copy link to this view'; }, 2000); }).catch(() => prompt('Copy this link', url));
  }
  function applyLink() {
    const m = location.hash.match(/^#map\?(.*)$/); if (!m) return; const q = new URLSearchParams(m[1]);
    A.setView({ g: q.get('g') || '', d: q.get('d') || '', k: q.get('k'), w: q.get('w') });
    if (q.get('lat')) setTimeout(() => viewer.camera.flyTo({ destination: C.Cartesian3.fromDegrees(+q.get('lon'), +q.get('lat'), +q.get('h') || 3e6), duration: 2 }), 3200);
  }

  // ---------- 8. record video (tab capture, so captions and voice are included) ----------
  let rec = null;
  async function record() {
    if (rec) { rec.stop(); return; }
    try {
      const stream = await navigator.mediaDevices.getDisplayMedia({ video: { frameRate: 30 }, audio: true, preferCurrentTab: true, selfBrowserSurface: 'include' });
      const chunks = []; rec = new MediaRecorder(stream, { mimeType: MediaRecorder.isTypeSupported('video/webm;codecs=vp9,opus') ? 'video/webm;codecs=vp9,opus' : 'video/webm' });
      rec.ondataavailable = e => e.data.size && chunks.push(e.data);
      rec.onstop = () => { stream.getTracks().forEach(t => t.stop()); const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(chunks, { type: 'video/webm' })); a.download = `infectorium-${new Date().toISOString().slice(0, 16).replace(/[:T]/g, '-')}.webm`; a.click(); rec = null; $('iRec').textContent = 'Record video'; };
      stream.getVideoTracks()[0].onended = () => rec && rec.state === 'recording' && rec.stop();
      rec.start(1000); $('iRec').textContent = 'Stop and save video';
    } catch (e) { A.card('<h3>Recording was not started</h3><p>Choose this tab and allow sharing to record. Tick "Share tab audio" to include the story voice.</p>'); }
  }
  const voice = on => { window.AtlasVoice = on && 'speechSynthesis' in window ? t => { speechSynthesis.cancel(); const u = new SpeechSynthesisUtterance(t); u.lang = 'en-IN'; u.rate = 0.98; speechSynthesis.speak(u); } : null; };

  // ---------- 9c. district report as a Word file ----------
  async function wordReport() {
    const h = $('gCard').querySelector('h3'); if (!h) return;
    if (!window.docx) await new Promise((ok, bad) => { const s = document.createElement('script'); s.src = 'https://cdn.jsdelivr.net/npm/docx@9.5.1/dist/index.iife.js'; s.onload = ok; s.onerror = bad; document.head.appendChild(s); });
    const D = window.docx, kids = [];
    kids.push(new D.Paragraph({ heading: D.HeadingLevel.TITLE, children: [new D.TextRun(h.textContent)] }));
    kids.push(new D.Paragraph({ children: [new D.TextRun({ text: `Infectorium district report · ${new Date().toISOString().slice(0, 10)} · infectorium.jaideeprao.com`, italics: true, size: 18 })] }));
    $('gCard').querySelectorAll('h4, p, li').forEach(el => { const t = el.innerText.trim(); if (!t || el.closest('.gBtns')) return;
      kids.push(el.tagName === 'H4' ? new D.Paragraph({ heading: D.HeadingLevel.HEADING_2, children: [new D.TextRun(t)] }) : new D.Paragraph({ bullet: el.tagName === 'LI' ? { level: 0 } : undefined, children: [new D.TextRun(t)] })); });
    kids.push(new D.Paragraph({ children: [new D.TextRun({ text: 'Sources: IDSP weekly outbreak reports (NCDC); Infectorium study tables; Open-Meteo; OpenStreetMap. MIT License, © 2026 Dr. Jaideep Rao M.', size: 16 })] }));
    const doc = new D.Document({ styles: { default: { document: { run: { font: 'Arial', size: 22 } } } }, sections: [{ children: kids }] });
    const blob = await D.Packer.toBlob(doc), a = document.createElement('a');
    a.href = URL.createObjectURL(blob); a.download = h.textContent.replace(/[^A-Za-z0-9 -]/g, '').trim().replace(/\s+/g, ' ') + ' Infectorium report.docx'; a.click();
  }
  // add a download button to every place card
  new MutationObserver(() => { const c = $('gCard'); if (!c || c.hidden || c.querySelector('#iDoc') || !/Within 75 km/i.test(c.innerText)) return;
    const b = document.createElement('div'); b.className = 'gBtns'; b.innerHTML = '<button id="iDoc" type="button">Download district report (Word)</button>'; c.appendChild(b); $('iDoc').onclick = wordReport; })
    .observe(document.body, { subtree: true, childList: true });

  function init() {
    A = window.AtlasAPI; C = A.C; viewer = A.viewer; OB = A.OB;
    $('iUnu').onchange = e => unusual(e.target.checked);
    $('iSil').onchange = e => silent(e.target.checked);
    $('iRate').onchange = e => rates(e.target.checked);
    $('iMosq').onchange = e => mosq(e.target.checked);
    $('iAir').onchange = e => air(e.target.checked);
    $('iWorld').onchange = e => world(e.target.checked);
    $('iNfhs').onchange = e => nfhs(e.target.value);
    $('iDelay').onclick = delay; $('iQuiz').onclick = quiz; $('iShare').onclick = share; $('iRec').onclick = record;
    $('iVoice').onchange = e => voice(e.target.checked);
    applyLink();
  }
  if (window.AtlasAPI) init(); else document.addEventListener('atlas-ready', init, { once: true });
})();
