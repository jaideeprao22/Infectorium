// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// Research layers: cause atlas, missed outbreaks, early-warning nowcast, climate 2050, what worked.
(function () {
  const $ = id => document.getElementById(id);
  let A, C, viewer, OB, CA = null, layer = null;
  const esc = s => A.esc(s), name = l => esc((window.INF_LABEL || {})[l] || l.replace(/_/g, ' '));
  const json = async u => { try { const r = await fetch(u); return r.ok ? r.json() : null; } catch (e) { return null; } };
  const list = h => { $('rList').innerHTML = h; };
  const clear = () => { if (layer) { viewer.entities.remove(layer); layer = null; } A.render(); };
  const ramp = t => C.Color.fromHsl(0.33 * (1 - Math.max(0, Math.min(1, t))), 0.95, 0.5, 0.9);
  const SYN = { fever: 'Acute fever', diarrhoea: 'Acute diarrhoea', hepatitis: 'Acute hepatitis', encephalitis: 'Encephalitis and meningitis', respiratory: 'Respiratory infection', vaccinepreventable: 'Fever with rash',
    entericfever: 'Enteric fever', sepsis: 'Sepsis', urinary: 'Urinary infection', zoonotic: 'Zoonotic', tuberculosis: 'Tuberculosis', sti: 'Sexually transmitted', parasitic: 'Parasitic', fungal: 'Fungal', vector: 'Vector-borne fever' };

  // ---------- cause atlas ----------
  async function causeLayer(v) {
    clear(); list(''); if (!v) return;
    const [syn, cause] = v.split('|'), d = CA[syn][cause], ss = Object.entries(d.states), mx = Math.max(...ss.map(s => s[1].est), 1);
    layer = viewer.entities.add(new C.Entity());
    ss.forEach(([s, o]) => { const c = OB.centre[s]; if (!c) return; const t = o.est / mx;
      viewer.entities.add({ parent: layer, position: C.Cartesian3.fromDegrees(c[1], c[0], 4000), ellipse: { semiMajorAxis: 60000 + 90000 * t, semiMinorAxis: 60000 + 90000 * t, height: 3000, material: ramp(t).withAlpha(0.55), outline: true, outlineColor: C.Color.WHITE.withAlpha(0.7) },
        label: { text: `${o.est}%`, font: '700 13px sans-serif', fillColor: C.Color.WHITE, outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE, disableDepthTestDistance: Number.POSITIVE_INFINITY } }); });
    list(`<h4>${name(cause)} among patients tested for ${esc(SYN[syn] || syn).toLowerCase()}</h4>` + ss.sort((a, b) => b[1].est - a[1].est).map(([s, o]) => `<a><b>${esc(s)}</b><span>${o.est}% (${o.lo}–${o.hi})</span><br><span class="gSrc">${o.studies} stud${o.studies > 1 ? 'ies' : 'y'}, ${o.n.toLocaleString()} tested; raw ${o.raw}%</span></a>`).join('') +
      `<p class="gSmall">All-India: ${d.national}%. Each state's figure is its studies' pooled result pulled toward the national value in proportion to how little evidence it has (empirical-Bayes beta-binomial; a state's weight is capped by its number of studies, since studies differ more than chance). 95% intervals in brackets. States without studies are left blank.</p>`);
    A.render();
  }

  // ---------- missed outbreaks ----------
  async function missed() {
    const m = await json('data/missed_IND.json'); if (!m) return;
    A.card(`<span class="gTag" style="background:#f97316;color:#111">Missed outbreaks</span><h3>How many outbreaks does IDSP see?</h3>
      <p>A second, independent list: ${m.papers_searched.toLocaleString()} PubMed records on outbreaks in India since 2009, read by fixed rules for disease, district and year. ${m.published_outbreaks} could be placed.</p>
      <p><b>${m.share_in_idsp}%</b> of these published outbreaks also appear in IDSP from the same district (within a year), and <b>${m.share_in_idsp_state}%</b> from the same state.</p>
      <h4>By disease (published · also in IDSP, same district)</h4><ol class="gBrief">${m.by_disease.slice(0, 12).map(([d, n, k]) => `<li>${esc(d)}: ${n} · <b>${k}</b></li>`).join('')}</ol>
      <p class="gSmall">Published outbreaks are larger and better investigated than most, so IDSP likely sees an even smaller share of all outbreaks: this is an upper bound on its reach. A full two-list estimate of the total needs the two lists to be independent, which they are not (many papers come from IDSP's own investigations), so none is shown. Influenza epidemics are mostly reported outside the outbreak list.</p>
      <p class="gSmall">PubMed search: ${esc(m.term)}</p>`);
  }

  // ---------- nowcast, climate, what worked: shown when their data files exist ----------
  async function nowcast() {
    const n = await window.INF_LIVE('nowcast_IND.json').catch(() => null);
    if (!n) return A.card('<h3>Early warning</h3><p>The early-warning model is being trained on page-view and weather data collected by the research job. It appears here once validated.</p>');
    A.card(n.html);
  }
  async function climate(on) {
    clear(); list(''); if (!on) return;
    const c = await window.INF_LIVE('climate_IND.json').catch(() => null);
    if (!c) { list('<p class="gSmall">The climate model is waiting for the weather and climate data being collected by the research job.</p>'); return; }
    layer = viewer.entities.add(new C.Entity());
    c.cells.forEach(o => { const t = Math.max(-1, Math.min(1, o.change / 50)), col = t >= 0 ? C.Color.fromHsl(0.02, 0.9, 0.5, 0.25 + 0.6 * t) : C.Color.fromHsl(0.6, 0.8, 0.5, 0.25 - 0.6 * t);
      viewer.entities.add({ parent: layer, rectangle: { coordinates: C.Rectangle.fromDegrees(o.lon - 0.5, o.lat - 0.5, o.lon + 0.5, o.lat + 0.5), material: col, height: 0 } }); });
    list(c.html); A.render();
  }
  async function worked() {
    const w = await json('data/worked_IND.json');
    if (!w) return A.card('<h3>What worked</h3><p>The programme-evaluation results are being prepared.</p>');
    A.card(w.html);
  }

  async function init() {
    A = window.AtlasAPI; C = A.C; viewer = A.viewer; OB = A.OB;
    CA = await json('data/causes_IND.json');
    if (CA) $('rCause').innerHTML = '<option value="">None</option>' + Object.entries(CA).map(([s, cs]) => `<optgroup label="${esc(SYN[s] || s)}">` + Object.entries(cs).sort((a, b) => b[1].national - a[1].national).map(([c, v]) => `<option value="${s}|${c}">${name(c)} · ${v.national}% nationally</option>`).join('') + '</optgroup>').join('');
    $('rCause').onchange = e => causeLayer(e.target.value);
    $('rMissed').onclick = missed; $('rNow').onclick = nowcast; $('rWorked').onclick = worked;
    $('rClim').onchange = e => climate(e.target.checked);
  }
  if (window.AtlasAPI) init(); else document.addEventListener('atlas-ready', init, { once: true });
})();
