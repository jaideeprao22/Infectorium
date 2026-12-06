// Infectorium website. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
(function () {
  let lang = 'en';
  const T = k => (I18N[lang] && I18N[lang][k] !== undefined ? I18N[lang][k] : I18N.en[k]);
  let OB = null, EV = null, META = null;
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

  function applyText() {
    document.documentElement.lang = lang;
    ['tag', 'nav-map', 'nav-causes', 'nav-about', 'howto2', 'howto-causes', 'syndrome', 'state', 'studies', 'named', 'tested', 'about-h']
      .forEach(k => { const el = $('t-' + k); if (el) el.textContent = T(k); });
    if ($('c-syn').options.length) $('c-syn').options[0].text = T('allDiseases');
    if (EV && OB) { fillStates(); renderCauses(); }
    renderAbout();
  }

  // Disease groups that also have a table of published studies.
  const STUDY = { 'Fever, cause unspecified': 'fever', 'Diarrhoeal and foodborne': 'diarrhoea', 'Viral hepatitis': 'hepatitis', 'Vector-borne': 'vector',
    'Encephalitis and meningitis': 'encephalitis', 'Zoonotic': 'zoonotic', 'Vaccine-preventable and rash': 'vaccinepreventable', 'Respiratory': 'respiratory', 'Enteric fever': 'entericfever' };
  const LABEL = { hav: 'hepatitis A virus', hev: 'hepatitis E virus', hbv: 'hepatitis B virus', hcv: 'hepatitis C virus', hdv: 'hepatitis D virus',
    ebv: 'Epstein-Barr virus', cmv: 'cytomegalovirus', hsv: 'herpes simplex virus', salmonella_typhi: 'Salmonella Typhi', denv1: 'DENV-1', denv2: 'DENV-2',
    denv3: 'DENV-3', denv4: 'DENV-4', denv_multiple: 'two or more dengue serotypes', p_falciparum: 'P. falciparum', p_vivax: 'P. vivax',
    p_mixed: 'mixed Plasmodium species', p_other: 'other Plasmodium species', any_pathogen: 'any cause found', mixed_infection: 'two or more infections',
    no_pathogen: 'no cause found', other_or_unlisted: 'other named causes',
    japanese_encephalitis: 'Japanese encephalitis virus', s_pneumoniae: 'Streptococcus pneumoniae', h_influenzae: 'Haemophilus influenzae', n_meningitidis: 'Neisseria meningitidis',
    varicella_zoster: 'varicella-zoster virus', parvovirus_b19: 'parvovirus B19', hhv6: 'human herpesvirus 6', cchf: 'Crimean-Congo haemorrhagic fever virus', kfd: 'Kyasanur Forest disease virus',
    rsv: 'respiratory syncytial virus', sars_cov_2: 'SARS-CoV-2', hmpv: 'human metapneumovirus', h1n1pdm09: 'influenza A(H1N1)pdm09', h3n2: 'influenza A(H3N2)',
    s_aureus: 'Staphylococcus aureus', k_pneumoniae: 'Klebsiella pneumoniae', salmonella_paratyphi_a: 'Salmonella Paratyphi A', salmonella_paratyphi_b: 'Salmonella Paratyphi B',
    salmonella_enteric: 'Salmonella Typhi or Paratyphi (not separated)', typhoid_serology: 'typhoid serology (Widal or similar)',
    other_cause: 'another named cause', other_virus: 'another named virus', other_bacteria: 'another named bacterium', tuberculosis: 'Mycobacterium tuberculosis',
    cryptococcus: 'Cryptococcus', nipah: 'Nipah virus', chandipura: 'Chandipura virus', west_nile: 'West Nile virus', measles: 'measles virus', mumps: 'mumps virus',
    rubella: 'rubella virus', diphtheria: 'Corynebacterium diphtheriae', pertussis: 'Bordetella pertussis', q_fever: 'Q fever (Coxiella burnetii)',
    rickettsia_other: 'rickettsial infection, group not stated', spotted_fever: 'spotted fever rickettsiae', murine_typhus: 'typhus group rickettsiae',
    brucella: 'Brucella', rabies: 'rabies virus', anthrax: 'Bacillus anthracis', chlamydophila: 'Chlamydia pneumoniae', mycoplasma: 'Mycoplasma pneumoniae',
    coronavirus_other: 'seasonal human coronavirus', influenza_a: 'influenza A', influenza_b: 'influenza B', leptospira: 'Leptospira',
    tb_clinical: 'tuberculosis, clinically diagnosed', rifampicin_resistant: 'rifampicin-resistant TB', ntm: 'non-tuberculous mycobacteria',
    e_coli: 'Escherichia coli', klebsiella_other: 'other Klebsiella', enterobacter: 'Enterobacter', proteus: 'Proteus', citrobacter: 'Citrobacter', pseudomonas: 'Pseudomonas',
    acinetobacter: 'Acinetobacter', cons: 'coagulase-negative staphylococci', enterococcus: 'Enterococcus', streptococcus: 'other streptococci', burkholderia: 'Burkholderia pseudomallei',
    candida: 'Candida', contaminant: 'contaminated cultures', asymptomatic_bacteriuria: 'asymptomatic bacteriuria', esbl: 'ESBL producers',
    syphilis: 'syphilis', gonorrhoea: 'Neisseria gonorrhoeae', chlamydia: 'Chlamydia trachomatis', trichomonas: 'Trichomonas vaginalis', bacterial_vaginosis: 'bacterial vaginosis',
    candidiasis: 'vulvovaginal candidiasis', hsv2: 'herpes simplex virus 2', hpv: 'human papillomavirus', hiv: 'HIV', mycoplasma_genitalium: 'Mycoplasma genitalium',
    lgv: 'lymphogranuloma venereum', leishmania: 'Leishmania (kala-azar, PKDL)', filaria: 'filaria', ascaris: 'Ascaris', hookworm: 'hookworm', trichuris: 'Trichuris',
    strongyloides: 'Strongyloides', enterobius: 'Enterobius', hymenolepis: 'Hymenolepis', taenia: 'Taenia', entamoeba: 'Entamoeba histolytica', giardia: 'Giardia',
    cryptosporidium: 'Cryptosporidium', cyclospora: 'Cyclospora', cystoisospora: 'Cystoisospora', blastocystis: 'Blastocystis', toxoplasma: 'Toxoplasma gondii',
    cysticercosis: 'cysticercosis', other_parasite: 'another named parasite', aspergillus: 'Aspergillus', mucorales: 'Mucorales (mucormycosis)', histoplasma: 'Histoplasma',
    pneumocystis: 'Pneumocystis jirovecii', dermatophytes: 'dermatophytes', other_fungus: 'another named fungus', c_auris: 'Candida auris', c_albicans: 'Candida albicans',
    c_tropicalis: 'Candida tropicalis', c_parapsilosis: 'Candida parapsilosis', candida_other: 'other Candida species' };
  const TYPED = { serotype: 1, species: 1, subtype: 1, organism: 1, resistance: 1 };
  const TYPE_NAMES = { denv1: 1, denv2: 1, denv3: 1, denv4: 1, denv_multiple: 1, p_falciparum: 1, p_vivax: 1, p_mixed: 1, p_other: 1, influenza_a: 1, influenza_b: 1, h1n1pdm09: 1, h3n2: 1,
    e_coli: 1, k_pneumoniae: 1, klebsiella_other: 1, enterobacter: 1, proteus: 1, citrobacter: 1, pseudomonas: 1, acinetobacter: 1, s_aureus: 1, cons: 1, enterococcus: 1,
    streptococcus: 1, s_pneumoniae: 1, salmonella_typhi: 1, burkholderia: 1, candida: 1, other_bacteria: 1, rifampicin_resistant: 1, esbl: 1, c_auris: 1, c_albicans: 1,
    c_tropicalis: 1, c_parapsilosis: 1, candida_other: 1 };
  // Study modules with no IDSP outbreak group of their own; IDSP diseases listed here still show their outbreaks.
  const EXTRA = [['Tuberculosis', 'tuberculosis', []], ['Sepsis and bloodstream infection', 'sepsis', []], ['Urinary tract infection', 'urinary', []],
    ['Sexually transmitted and reproductive tract infections', 'sti', []], ['Parasitic infections', 'parasitic', ['Amoebiasis', 'Filariasis', 'Kala-azar']], ['Fungal infections', 'fungal', []]];
  const extraOf = v => String(v).startsWith('x:') ? EXTRA.find(e => e[1] === v.slice(2)) : null;
  const synKey = () => { const v = $('c-syn').value; if (v === '') return null; const x = extraOf(v); return x ? x[1] : STUDY[OB.groups[+v]] || null; };
  function fillGroups() {
    $('c-syn').innerHTML = `<option value="">${esc(T('allDiseases'))}</option>` + OB.groups.map((g, i) => `<option value="${i}">${esc(g)}</option>`).join('')
      + EXTRA.map(e => `<option value="x:${e[1]}">${esc(e[0])}</option>`).join('');
  }
  function fillStates() {
    const sel = $('c-state'), cur = sel.value;
    sel.innerHTML = `<option value="">${esc(T('allIndia'))}</option>` + OB.states.map(s => `<option>${esc(s)}</option>`).join('');
    if ([...sel.options].some(o => o.value === cur)) sel.value = cur;
  }
  function renderOutbreaks() {
    const g = $('c-syn').value, st = $('c-state').value, si = st === '' ? -1 : OB.states.indexOf(st), agg = {}, x = extraOf(g);
    const xd = x ? new Set(x[2].map(n => OB.diseases.indexOf(n)).filter(i => i >= 0)) : null;
    let total = 0;
    OB.rows.forEach(r => {
      if ((x ? !xd.has(r[2]) : (g !== '' && r[3] !== +g)) || (si >= 0 && r[0] !== si)) return;
      const a = agg[r[2]] || (agg[r[2]] = { o: 0, c: 0, d: 0, p: {} });
      a.o++; total++; a.c += +r[4] || 0; a.d += +r[5] || 0;
      if (r[9]) String(r[9]).split(/[,;]/).forEach(x => { x = x.trim(); if (x) a.p[x] = (a.p[x] || 0) + 1; });
    });
    const list = Object.entries(agg).sort((a, b) => b[1].o - a[1].o);
    const studyOnly = x && !xd.size;
    $('c-ob').style.display = studyOnly ? 'none' : '';
    $('c-obsum').textContent = studyOnly ? 'This group is covered by published studies only: see the table below.' : T('obsum')(total.toLocaleString(), list.length);
    $('c-ob').tHead.innerHTML = `<tr><th>${T('disease')}</th><th>${T('nOutbreaks')}</th><th>${T('nCases')}</th><th>${T('nDeaths')}</th><th>${T('posNotes')}</th></tr>`;
    $('c-ob').tBodies[0].innerHTML = list.map(([d, a]) =>
      `<tr><td>${esc(OB.diseases[d])}</td><td>${a.o.toLocaleString()}</td><td>${a.c.toLocaleString()}</td><td>${a.d.toLocaleString()}</td><td>` +
      esc(Object.entries(a.p).sort((x, y) => y[1] - x[1]).slice(0, 6).map(([k, n]) => k.replace(/_/g, ' ') + ' ' + n).join(', ')) + '</td></tr>').join('');
  }
  function renderCauses() {
    renderOutbreaks();
    const syn = synKey(), st = $('c-state').value, E = syn && EV[syn];
    $('c-studywrap').style.display = E ? '' : 'none';
    if (!E) return;
    const studies = E.studies.filter(s => st === '' || s.state === st), ids = new Set(studies.map(s => s.id));
    const keep = new Set(studies.filter(s => !s.duplicate_of).map(s => s.id));
    const agg = {}, seenTyped = new Set(E.results.filter(r => TYPED[r[7]]).map(r => r[1]));
    E.results.forEach(([sid, p, pos, n, pct, basis, note, grp]) => {
      if (TYPED[grp]) p = p + '\u0001';
      if (!keep.has(sid)) return;
      const a = agg[p] || (agg[p] = { studies: new Set(), pos: 0, n: 0, pcts: [] });
      a.studies.add(sid); if (pos != null && n) { a.pos += pos; a.n += n; } if (pct != null) a.pcts.push(pct);
    });
    $('c-summary').textContent = T('summary')(studies.length, studies.filter(s => s.to_confirm).length);
    $('c-table').tHead.innerHTML = `<tr><th>${T('pathogen')}</th><th>${T('nStudies')}</th><th>${T('pooled')}</th><th>${T('pct')}</th><th>${T('range')}</th></tr>`;
    $('c-table').tBodies[0].innerHTML = Object.entries(agg).sort((a, b) => b[1].studies.size - a[1].studies.size).map(([p, a]) =>
      `<tr><td>${p.endsWith('\u0001') ? esc(LABEL[p.slice(0, -1)] || p.slice(0, -1).replace(/_/g, ' ')) + ` <span class="small">(${esc(T('typed'))})</span>` : esc(LABEL[p] || p.replace(/_/g, ' ')) + (seenTyped.has(p) ? ` <span class="small">(${esc(T('allTested'))})</span>` : '')}</td><td>${a.studies.size}</td><td>${a.n ? a.pos.toLocaleString() + ' / ' + a.n.toLocaleString() : ''}</td>` +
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
    const dl = f => `<a href="https://github.com/jaideeprao22/Infectorium/raw/main/countries/IN/data/${f}">${f}</a>`;
    $('about-body').innerHTML = `
      <p><b>India's First All-Disease Infection Atlas with an MIT License.</b> Built from India's IDSP weekly outbreak reports by Dr. Jaideep Rao M., MBBS, MD Community Medicine.</p>
      <p>Infectorium (first released on 5 December 2026) joins two kinds of open evidence, coded by place and time. <b>Outbreaks</b>: every outbreak a country's surveillance system publishes, one row each. <b>Causes</b>: what published studies found when patients with a syndrome were tested. India is the first country${m ? `: ${m.outbreaks.toLocaleString()} outbreaks from ${m.first_year} to ${m.last_report}, ${m.evidence_studies.fever} fever studies, ${m.evidence_studies.diarrhoea} acute diarrhoea studies${m.evidence_studies.hepatitis ? `, ${m.evidence_studies.hepatitis} acute hepatitis studies` : ''}${m.evidence_studies.vector ? `, ${m.evidence_studies.vector} vector-borne fever studies` : ''}${m.evidence_studies.encephalitis ? `, ${m.evidence_studies.encephalitis} encephalitis and meningitis studies, ${m.evidence_studies.zoonotic} zoonotic infection studies, ${m.evidence_studies.vaccinepreventable} vaccine-preventable and rash illness studies, ${m.evidence_studies.respiratory} respiratory infection studies and ${m.evidence_studies.entericfever} enteric fever studies` : ''}${m.evidence_studies.tuberculosis ? `, ${m.evidence_studies.tuberculosis} tuberculosis studies, ${m.evidence_studies.sepsis} sepsis and bloodstream infection studies, ${m.evidence_studies.urinary} urinary tract infection studies, ${m.evidence_studies.sti} sexually transmitted infection studies, ${m.evidence_studies.parasitic} parasitic infection studies and ${m.evidence_studies.fungal} fungal infection studies` : ''}` : ''}.</p>
      <h3>Data for India</h3>
      <ul><li>${dl('idsp_outbreaks_v0.1.csv')} – IDSP weekly outbreak reports, one row per outbreak</li><li>${dl('idsp_report_index_v0.1.csv')} – the weekly reports and checks</li><li>${dl('district_points_v0.1.csv')} – where each district name is drawn, and how it was placed</li>
      <li>${dl('fever_studies_v0.2.csv')}, ${dl('fever_results_v0.2.csv')}, ${dl('fever_screening_log_v0.2.csv')}</li>
      <li>${dl('diarrhoea_studies_v0.1.csv')}, ${dl('diarrhoea_results_v0.1.csv')}, ${dl('diarrhoea_screening_log_v0.1.csv')}</li>
      <li>${dl('hepatitis_studies_v0.1.csv')}, ${dl('hepatitis_results_v0.1.csv')}, ${dl('hepatitis_screening_log_v0.1.csv')}</li>
      <li>${dl('vectorborne_studies_v0.1.csv')}, ${dl('vectorborne_results_v0.1.csv')}, ${dl('vectorborne_screening_log_v0.1.csv')}</li>
      ${['encephalitis', 'zoonotic', 'vaccinepreventable', 'respiratory', 'entericfever', 'tuberculosis', 'sepsis', 'urinary', 'sti', 'parasitic', 'fungal'].map(k => `<li>${dl(k + '_studies_v0.1.csv')}, ${dl(k + '_results_v0.1.csv')}, ${dl(k + '_screening_log_v0.1.csv')}</li>`).join('')}</ul>
      <p>World outbreak news is read live from the World Health Organization; the satellite pictures come from NASA; weather comes from Open-Meteo. District dots sit at the district town using the GeoNames town list (CC BY 4.0), or at the state centre when a name could not be placed.</p>
      <p>The outbreak table updates every week from the National Centre for Disease Control. Methods, checks and limits are in the methods document in the repository's docs folder.</p>
      <h3>How to cite</h3><p>Dr. Jaideep Rao M. Infectorium, version 1.2.0. Zenodo; 2026. MIT License. <a href="https://doi.org/10.5281/zenodo.24855381" target="_blank" rel="noopener">https://doi.org/10.5281/zenodo.24855381</a></p>
      <h3>Licence and sources</h3><p>The code, table structure and documents are released under the MIT License. The investigation notes in the outbreak table are quoted from the Integrated Disease Surveillance Programme reports of the Ministry of Health and Family Welfare, Government of India; every row links to its report. Study results are facts reported in the cited papers; every row carries its DOI or PubMed ID.</p>
      <h3>Contribute</h3><p>Researchers can add studies or another country's data: see CONTRIBUTING.md in the repository. To report a wrong outbreak row, open an issue on GitHub.</p>`;
  }

  function show(view) {
    view = String(view).split("?")[0] || "map";
    if (!['map', 'causes', 'about'].includes(view)) view = 'map';
    ['map', 'causes', 'about'].forEach(v => { $('view-' + v).classList.toggle('on', v === view); document.querySelector(`nav a[data-view=${v}]`).classList.toggle('on', v === view); });
    document.body.classList.toggle('globeOn', view === 'map');
    if (view === 'map') { if (OB) window.AtlasGlobe.start(OB); setTimeout(() => window.AtlasGlobe.resize(), 60); }
  }
  // The globe's cards link here: open "What causes it" on a syndrome and a state.
  window.AtlasCauses = (syn, state) => {
    const gi = OB.groups.findIndex(g => STUDY[g] === syn), xe = EXTRA.find(e => e[1] === syn);
    $('c-syn').value = xe ? 'x:' + syn : gi < 0 ? '' : String(gi); fillStates();
    if ([...$('c-state').options].some(o => o.value === state)) $('c-state').value = state;
    renderCauses();
  };

  async function init() {
    [OB, EV, META] = await Promise.all(['data/outbreaks_IND.json', 'data/evidence_IND.json', 'data/meta.json'].map(u => fetch(u).then(r => r.json())));
    window.__EV = EV; window.__LABEL = LABEL;
    $('c-syn').addEventListener('change', renderCauses);
    $('c-state').addEventListener('change', renderCauses);
    fillGroups(); applyText();
    if ($('view-map').classList.contains('on')) window.AtlasGlobe.start(OB);
  }

  window.addEventListener('hashchange', () => show((location.hash || '#map').slice(1)));
  show((location.hash || '#map').slice(1));
  init().catch(e => { $('gDate').textContent = 'Data could not load: ' + e; });
})();
