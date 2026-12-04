// Infection Atlas website. MIT License, Copyright (c) 2026 Jaideep Rao M.
(function () {
  let lang = 'en'; try { lang = localStorage.getItem('ia-lang') || 'en'; } catch (e) {}
  const T = k => (I18N[lang] && I18N[lang][k] !== undefined ? I18N[lang][k] : I18N.en[k]);
  let OB = null, EV = null, META = null, map = null, layer = null, curState = null;
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  function applyText() {
    document.documentElement.lang = lang === 'te' ? 'te' : 'en';
    ['tag', 'nav-map', 'nav-causes', 'nav-about', 'howto', 'howto2', 'howto-map', 'howto-causes', 'group', 'disease', 'from', 'to', 'peryear', 'countries', 'syndrome', 'state', 'studies', 'about-h']
      .forEach(k => { const el = $('t-' + k); if (el) el.textContent = T(k); });
    $('lang').textContent = lang === 'en' ? 'తెలుగు' : 'English';
    const syn = $('c-syn'); syn.options[0].text = T('fever'); syn.options[1].text = T('diarrhoea');
    if (OB) { fillSelect($('f-group'), OB.groups, true); fillDiseases(); renderMap(); renderPanel(); }
    if (EV) { fillStates(); renderCauses(); }
    renderAbout();
  }

  function fillSelect(sel, values, keep) {
    const cur = sel.value;
    sel.innerHTML = `<option value="">${esc(T('all'))}</option>` + values.map((v, i) => `<option value="${i}">${esc(v)}</option>`).join('');
    if (keep) sel.value = cur;
  }
  function fillDiseases() {
    const g = $('f-group').value, sel = $('f-disease'), cur = sel.value;
    const used = new Set(OB.rows.filter(r => g === '' || r[3] == g).map(r => r[2]));
    sel.innerHTML = `<option value="">${esc(T('all'))}</option>` + OB.diseases.map((d, i) => used.has(i) ? `<option value="${i}">${esc(d)}</option>` : '').join('');
    if ([...sel.options].some(o => o.value === cur)) sel.value = cur;
  }
  function filtered() {
    const g = $('f-group').value, d = $('f-disease').value, a = +$('f-from').value, b = +$('f-to').value;
    return OB.rows.filter(r => (g === '' || r[3] == g) && (d === '' || r[2] == d) && r[7] >= a && r[7] <= b);
  }

  function renderMap() {
    const rows = filtered(), count = {};
    rows.forEach(r => { if (r[0] >= 0) count[r[0]] = (count[r[0]] || 0) + 1; });
    if (layer) layer.remove();
    layer = L.layerGroup().addTo(map);
    const max = Math.max(1, ...Object.values(count));
    Object.entries(count).forEach(([si, n]) => {
      const name = OB.states[si], c = OB.centre[name];
      if (!c) return;
      L.circleMarker(c, { radius: 5 + 28 * Math.sqrt(n / max), color: '#1f3864', weight: 1, fillColor: '#2f6db3', fillOpacity: 0.55 })
        .bindTooltip(`${esc(name)}: ${n.toLocaleString()} ${esc(T('outbreaks'))}`)
        .on('click', () => { curState = +si; renderPanel(); })
        .addTo(layer);
    });
    const years = {};
    rows.forEach(r => { years[r[7]] = (years[r[7]] || 0) + 1; });
    const ys = Object.keys(years).map(Number).sort((x, y) => x - y), ym = Math.max(1, ...Object.values(years));
    $('chart').innerHTML = ys.map(y => `<div class="bar" style="height:${Math.max(2, 100 * years[y] / ym)}%" title="${y}: ${years[y]}"><span>${String(y).slice(2)}</span></div>`).join('');
  }

  function renderPanel() {
    if (curState === null) { $('panel-title').textContent = ''; $('panel-body').textContent = T('tapCircle'); return; }
    const rows = filtered().filter(r => r[0] === curState).sort((a, b) => (b[6] || '').localeCompare(a[6] || '') || b[7] - a[7]);
    $('panel-title').textContent = `${OB.states[curState]}: ${rows.length.toLocaleString()} ${T('outbreaks')}`;
    const show = rows.slice(0, 300);
    $('panel-body').innerHTML = (rows.length > 300 ? `<p class="small">${esc(T('showing'))} 300 ${esc(T('of'))} ${rows.length}</p>` : '') + show.map(r =>
      `<div class="ob"><b>${esc(OB.diseases[r[2]])}</b> · ${esc(r[1])}<br>${r[4] != null ? r[4] + ' ' + esc(T('cases')) : ''}${r[5] ? ', ' + r[5] + ' ' + esc(T('deaths')) : ''}` +
      `${r[6] ? ' · ' + esc(T('started')) + ' ' + esc(r[6]) : ' · ' + r[7] + ' wk ' + r[8]}${r[9] ? '<br><span class="small">' + esc(T('foundPos')) + ': ' + esc(r[9]) + '</span>' : ''}` +
      ` · <a href="${esc(OB.reports[r[10]])}" target="_blank" rel="noopener">${esc(T('report'))}</a></div>`).join('');
  }

  function fillStates() {
    const syn = $('c-syn').value, sel = $('c-state'), cur = sel.value;
    const states = [...new Set(EV[syn].studies.map(s => s.state).filter(s => s && s !== 'multiple'))].sort();
    sel.innerHTML = `<option value="">${esc(T('allIndia'))}</option>` + states.map(s => `<option>${esc(s)}</option>`).join('');
    if ([...sel.options].some(o => o.value === cur)) sel.value = cur;
  }
  function renderCauses() {
    const syn = $('c-syn').value, st = $('c-state').value, E = EV[syn];
    const studies = E.studies.filter(s => st === '' || s.state === st), ids = new Set(studies.map(s => s.id));
    const keep = new Set(studies.filter(s => !s.duplicate_of).map(s => s.id));
    const agg = {};
    E.results.forEach(([sid, p, pos, n, pct]) => {
      if (!keep.has(sid)) return;
      const a = agg[p] || (agg[p] = { studies: new Set(), pos: 0, n: 0, pcts: [] });
      a.studies.add(sid); if (pos != null && n) { a.pos += pos; a.n += n; } if (pct != null) a.pcts.push(pct);
    });
    $('c-summary').textContent = T('summary')(studies.length, studies.filter(s => s.to_confirm).length);
    $('c-table').tHead.innerHTML = `<tr><th>${T('pathogen')}</th><th>${T('nStudies')}</th><th>${T('pooled')}</th><th>${T('pct')}</th><th>${T('range')}</th></tr>`;
    $('c-table').tBodies[0].innerHTML = Object.entries(agg).sort((a, b) => b[1].studies.size - a[1].studies.size).map(([p, a]) =>
      `<tr><td>${esc(p.replace(/_/g, ' '))}</td><td>${a.studies.size}</td><td>${a.n ? a.pos.toLocaleString() + ' / ' + a.n.toLocaleString() : ''}</td>` +
      `<td>${a.n ? (100 * a.pos / a.n).toFixed(1) : ''}</td><td>${a.pcts.length ? Math.min(...a.pcts).toFixed(1) + '–' + Math.max(...a.pcts).toFixed(1) + '%' : ''}</td></tr>`).join('');
    $('c-studies').tHead.innerHTML = `<tr><th>${T('study')}</th><th>${T('state')}</th><th>${T('place')}</th><th>${T('period')}</th><th>${T('n')}</th></tr>`;
    $('c-studies').tBodies[0].innerHTML = studies.sort((a, b) => (b.year || '').localeCompare(a.year || '')).map(s => {
      const link = s.doi ? `https://doi.org/${encodeURI(s.doi)}` : (s.pmid ? `https://pubmed.ncbi.nlm.nih.gov/${s.pmid}/` : '');
      const tags = (s.to_confirm ? ` <span class="small">(${T('confirm')})</span>` : '') + (s.duplicate_of ? ` <span class="small">(${T('repeats')} ${esc(s.duplicate_of)})</span>` : '');
      return `<tr><td>${link ? `<a href="${esc(link)}" target="_blank" rel="noopener">${esc(s.author)} ${esc(s.year)}</a>` : esc(s.author + ' ' + s.year)}${tags}</td>` +
        `<td>${esc(s.state)}</td><td>${esc(s.place)}</td><td>${esc(s.period)}</td><td>${esc(s.n)}</td></tr>`;
    }).join('');
  }

  function renderAbout() {
    const m = META && META.countries.IND;
    const dl = f => `<a href="https://github.com/jaideeprao22/infection-atlas/raw/main/countries/IN/data/${f}">${f}</a>`;
    $('about-body').innerHTML = `
      <p>Infection Atlas joins two kinds of open evidence, coded by place and time. <b>Outbreaks</b>: every outbreak a country's surveillance system publishes, one row each. <b>Causes</b>: what published studies found when patients with a syndrome were tested. India is the first country${m ? `: ${m.outbreaks.toLocaleString()} outbreaks from ${m.first_year} to ${m.last_report}, ${m.evidence_studies.fever} fever studies and ${m.evidence_studies.diarrhoea} acute diarrhoea studies` : ''}.</p>
      <h3>Data for India</h3>
      <ul><li>${dl('idsp_outbreaks_v0.1.csv')} – IDSP weekly outbreak reports, one row per outbreak</li><li>${dl('idsp_report_index_v0.1.csv')} – the weekly reports and checks</li>
      <li>${dl('fever_studies_v0.2.csv')}, ${dl('fever_results_v0.2.csv')}, ${dl('fever_screening_log_v0.2.csv')}</li>
      <li>${dl('diarrhoea_studies_v0.1.csv')}, ${dl('diarrhoea_results_v0.1.csv')}, ${dl('diarrhoea_screening_log_v0.1.csv')}</li></ul>
      <p>The outbreak table updates every week from the National Centre for Disease Control. Methods, checks and limits are in the methods document in the repository's docs folder.</p>
      <h3>How to cite</h3><p>Jaideep Rao M. Infection Atlas, version 0.1. 2026. MIT License. https://github.com/jaideeprao22/infection-atlas</p>
      <h3>Licence and sources</h3><p>The code, table structure and documents are released under the MIT License. The investigation notes in the outbreak table are quoted from the Integrated Disease Surveillance Programme reports of the Ministry of Health and Family Welfare, Government of India; every row links to its report. Study results are facts reported in the cited papers; every row carries its DOI or PubMed ID.</p>
      <h3>Contribute</h3><p>Researchers can add studies or another country's data: see CONTRIBUTING.md in the repository. To report a wrong outbreak row, open an issue on GitHub.</p>`;
  }

  function show(view) {
    ['map', 'causes', 'about'].forEach(v => { $('view-' + v).classList.toggle('on', v === view); document.querySelector(`nav a[data-view=${v}]`).classList.toggle('on', v === view); });
    if (view === 'map' && map) setTimeout(() => map.invalidateSize(), 50);
  }

  async function init() {
    map = L.map('map', { worldCopyJump: true }).setView([22.5, 80], 4);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 10, attribution: '© OpenStreetMap contributors' }).addTo(map);
    [OB, EV, META] = await Promise.all(['data/outbreaks_IND.json', 'data/evidence_IND.json', 'data/meta.json'].map(u => fetch(u).then(r => r.json())));
    const years = [...new Set(OB.rows.map(r => r[7]))].sort((a, b) => a - b);
    $('f-from').innerHTML = years.map(y => `<option>${y}</option>`).join(''); $('f-to').innerHTML = $('f-from').innerHTML;
    $('f-from').value = years[0]; $('f-to').value = years[years.length - 1];
    ['f-group', 'f-disease', 'f-from', 'f-to'].forEach(id => $(id).addEventListener('change', () => { if (id === 'f-group') fillDiseases(); renderMap(); renderPanel(); }));
    $('c-syn').addEventListener('change', () => { fillStates(); renderCauses(); });
    $('c-state').addEventListener('change', renderCauses);
    applyText();
  }

  $('lang').addEventListener('click', () => { lang = lang === 'en' ? 'te' : 'en'; try { localStorage.setItem('ia-lang', lang); } catch (e) {} applyText(); });
  window.addEventListener('hashchange', () => show((location.hash || '#map').slice(1)));
  show((location.hash || '#map').slice(1));
  init().catch(e => { $('panel-body').textContent = 'Data could not load: ' + e; });
})();
