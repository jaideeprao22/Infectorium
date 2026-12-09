// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// Current outbreak alerts for India, refreshed every 3 hours (.github/workflows/alerts.yml, tools/fetch_alerts.py).
// Verified alerts come from official statements; the others are grouped news reports and say so.
(function () {
  const $ = id => document.getElementById(id);
  let A, C, viewer, AL = null, layer = null, pulse = null;
  const esc = s => A.esc(s);
  const load = async () => (AL = AL || await fetch('data/alerts_IND.json', { cache: 'no-store' }).then(r => r.json()));
  const link = (u, t) => `<a href="${esc(u)}" target="_blank" rel="noopener">${esc(t)}</a>`;

  async function layerOn(on) {
    if (layer) { viewer.entities.remove(layer); layer = null; } if (pulse) { clearInterval(pulse); pulse = null; } A.render(); if (!on) return;
    await load(); layer = viewer.entities.add(new C.Entity()); let t = 0;
    AL.alerts.forEach((a, i) => {
      const col = C.Color.fromCssColorString(a.verified ? '#ff1744' : '#fb923c');
      viewer.entities.add({ parent: layer, position: C.Cartesian3.fromDegrees(a.lon, a.lat, 4000),
        point: { pixelSize: new C.CallbackProperty(() => (a.verified ? 16 : 11) + (a.verified ? 6 * Math.abs(Math.sin(t)) : 0), false), color: col, outlineColor: C.Color.WHITE, outlineWidth: 2.5, disableDepthTestDistance: Number.POSITIVE_INFINITY },
        label: { text: `${a.verified ? 'ALERT' : 'News'}: ${a.disease}, ${a.place.split(',')[0]}`, font: '700 13px sans-serif', fillColor: a.verified ? C.Color.fromCssColorString('#fecaca') : C.Color.fromCssColorString('#fed7aa'), outlineColor: C.Color.BLACK, outlineWidth: 3, style: C.LabelStyle.FILL_AND_OUTLINE,
          pixelOffset: new C.Cartesian2(0, -22), distanceDisplayCondition: new C.DistanceDisplayCondition(0, a.verified ? 2.5e7 : 6e6), disableDepthTestDistance: Number.POSITIVE_INFINITY },
        properties: { t: 'alert', k: i } });
    });
    if (AL.alerts.some(a => a.verified)) pulse = setInterval(() => { t += 0.25; A.render(); }, 80);
    A.render();
  }

  function card(i) {
    const a = AL.alerts[i]; if (!a) return;
    A.card(`<span class="gTag" style="background:${a.verified ? '#ff1744' : '#fb923c'};color:#111">${a.verified ? 'Current alert · official' : 'Current alert · news reports'}</span>
      <h3>${esc(a.disease)}: ${esc(a.place)}</h3><p class="gSub">First reported ${esc(a.first)} · latest ${esc(a.last)}${a.level === 'state' ? ' · placed at the state centre' : ''}</p>
      ${a.status ? `<p>${esc(a.status)}</p>` : ''}${a.response ? `<h4>Response</h4><p>${esc(a.response)}</p>` : ''}
      ${a.verified ? '' : '<p class="gSmall">Grouped from news headlines that name this disease and place. A news report is a signal to check, until an official statement confirms it.</p>'}
      <h4>Sources</h4>${a.items.map(x => `<p>${link(x.url, x.title)} <span class="gSrc">${esc(x.date)} · ${esc(x.source)}${x.official ? ' · official' : ''}</span></p>`).join('')}
      <p class="gSrc">Infectorium current alerts, read ${esc(AL.updated.replace('T', ' ').replace('Z', ' UTC'))}; refreshed every 3 hours. IDSP weekly reports confirm outbreaks weeks later.</p>`);
    A.fly(a.lat, a.lon, 9e5);
  }

  function init() {
    A = window.AtlasAPI; C = A.C; viewer = A.viewer;
    load().then(() => {
      const v = AL.alerts.filter(a => a.verified), n = AL.alerts.filter(a => !a.verified);
      $('aList').innerHTML = AL.alerts.length ? AL.alerts.slice(0, 8).map((a, i) => `<a href="#" data-a="${i}"><b style="color:${a.verified ? '#ff8a80' : '#fdba74'}">${a.verified ? 'ALERT' : 'News'}</b> ${esc(a.disease)}, ${esc(a.place)} <span class="gSrc">${esc(a.last)}</span></a>`).join('') +
        `<p class="gSrc">${v.length} official, ${n.length} from news, last ${AL.keep_days} days · read ${esc(AL.updated.slice(0, 16).replace('T', ' '))} UTC</p>` : '<p class="gSmall">No current alerts in the last 30 days.</p>';
      $('aList').querySelectorAll('[data-a]').forEach(el => { el.onclick = e => { e.preventDefault(); card(+el.dataset.a); }; });
      window.__TICKA = AL.alerts.filter(a => a.verified).map(a => ({ src: 'ALERT', url: a.items[0] ? a.items[0].url : '#', date: a.last, title: `${a.disease}, ${a.place}` }));
      if ($('aOn').checked) layerOn(true);
    }).catch(() => { $('aList').innerHTML = '<p class="gSmall">Alerts unavailable just now.</p>'; });
    $('aOn').onchange = e => layerOn(e.target.checked);
    new C.ScreenSpaceEventHandler(viewer.scene.canvas).setInputAction(ev => {
      const p = viewer.scene.pick(ev.position);
      if (p && p.id && p.id.properties && p.id.properties.t && p.id.properties.t.getValue() === 'alert') card(p.id.properties.k.getValue());
    }, C.ScreenSpaceEventType.LEFT_CLICK);
  }
  if (window.AtlasAPI) init(); else document.addEventListener('atlas-ready', init, { once: true });
})();
