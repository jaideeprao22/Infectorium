// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// Live current-alerts endpoint. GitHub's timed jobs can run hours late, so the site asks this function instead: it reads
// the same news and official searches as tools/fetch_alerts.py at the moment of the request (the result is cached for
// 30 minutes), adds them to the saved alerts (which keep the last 30 days and the hand-entered detail), and ranks every
// alert automatically: official, confirmed by 3 or more outlets in 7 days, high-risk disease, or news.
// The word lists, patterns and place names come from data/gazetteer_IND.json, written by tools/fetch_alerts.py.
const RANK = { official: 0, confirmed: 1, priority: 2, news: 3 };

function items(xml) {
  const out = [], tag = (s, t) => { const m = s.match(new RegExp(`<${t}[^>]*>([\\s\\S]*?)</${t}>`)); return m ? m[1].replace(/<!\[CDATA\[|\]\]>/g, '').trim() : ''; };
  const dec = s => s.replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>');
  for (const m of xml.matchAll(/<item>([\s\S]*?)<\/item>/g)) out.push({ title: dec(tag(m[1], 'title')), link: dec(tag(m[1], 'link')), source: dec(tag(m[1], 'source')), date: tag(m[1], 'pubDate') });
  return out;
}

module.exports = async (req, res) => {
  // newest saved files from the live-data branch; the copies shipped inside the function are the fallback
  const live = (f, own) => fetch('https://raw.githubusercontent.com/jaideeprao22/Infectorium/live-data/site/data/' + f, { signal: AbortSignal.timeout(6000) }).then(r => { if (!r.ok) throw r; return r.json(); }).catch(() => own);
  const [saved, G] = await Promise.all([live('alerts_IND.json', require('../data/alerts_IND.json')), live('gazetteer_IND.json', require('../data/gazetteer_IND.json'))]);
  const C = G.config, now = Date.now(), day = t => new Date(t).toISOString().slice(0, 10);
  const re = p => new RegExp(p, 'i'), EVENT = re(C.event), EXCLUDE = re(C.exclude), ADVISORY = re(C.advisory), OFFICIAL = re(C.official);
  const esc = s => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const names = Object.keys(G.dist).sort((a, b) => b.length - a.length), states = Object.keys(G.states).sort((a, b) => b.length - a.length);
  const DIST = new RegExp(`\\b(${names.map(esc).join('|')})\\b`, 'i'), STATE = new RegExp(`\\b(${states.map(esc).join('|')})\\b`, 'gi');
  const alerts = {}; (saved.alerts || []).forEach(a => { alerts[a.key || `${a.disease}|${a.place}`] = JSON.parse(JSON.stringify(a)); });
  const verified = Object.values(alerts).filter(a => a.verified);
  const seen = new Set(Object.values(alerts).flatMap(a => a.items.map(i => i.url)));
  const pick = (entries, named) => {
    const c = entries.filter(e => named.includes(e[1])); const list = c.length ? c : entries;
    const ts = list.filter(e => e[1] === 'Telangana');
    if (ts.length && list.some(e => e[1] === 'Andhra Pradesh')) return ts[0];
    return list.reduce((a, b) => (b[4] > a[4] ? b : a));
  };
  const feeds = await Promise.all(C.queries.map(q => fetch('https://news.google.com/rss/search?' + new URLSearchParams({ q, hl: 'en-IN', gl: 'IN', ceid: 'IN:en' }),
    { headers: { 'User-Agent': 'Mozilla/5.0 (Infectorium alerts; +https://infectorium.jaideeprao.com)' } }).then(r => (r.ok ? r.text() : '')).catch(() => '')));
  let fresh = 0;
  feeds.forEach(xml => items(xml).forEach(it => {
    let { title, link, source } = it; const t = Date.parse(it.date);
    if (!title || isNaN(t) || now - t > C.keep_days * 864e5 || seen.has(link)) return;
    if (source && title.endsWith(' - ' + source)) title = title.slice(0, -(' - ' + source).length).trim();
    const text = ' ' + title.toLowerCase() + ' ';
    const dis = Object.keys(C.diseases).find(d => C.diseases[d].some(w => text.includes(w)));
    if (!dis || !EVENT.test(title) || EXCLUDE.test(text)) return;
    const named = [...new Set([...title.matchAll(STATE)].map(m => states.find(s => s.toLowerCase() === m[1].toLowerCase())))];
    let place, level, lat, lon; const m = title.match(DIST);
    if (m) {
      const e = pick(G.dist[m[1].toLowerCase()], named); place = `${e[0]}, ${e[1]}`; level = 'district'; lat = e[2]; lon = e[3];
      const v = verified.find(a => a.disease === dis && a.place.endsWith(', ' + e[1]));
      if (v && v.place !== place && !/\b(positive|suspected|cases?|deaths?|died|toll|quarantin)/.test(text)) { place = v.place; lat = v.lat; lon = v.lon; }
    } else {
      if (!named.length || ADVISORY.test(title)) return;
      const st = named.find(x => Object.values(alerts).some(a => a.disease === dis && a.place.endsWith(x))) || named[named.length - 1];
      [lat, lon] = G.states[st]; place = st; level = 'state';
      const home = Object.values(alerts).find(a => a.disease === dis && a.level === 'district' && a.place.endsWith(', ' + st));
      if (home) { place = home.place; level = 'district'; lat = home.lat; lon = home.lon; }
    }
    const key = `${dis}|${place}`, a = alerts[key] = alerts[key] || { key, disease: dis, place, level, lat, lon, verified: false, first: day(t), items: [] };
    a.items.push({ title, source, date: day(t), url: link, official: OFFICIAL.test(source) });
    if (day(t) < a.first) a.first = day(t);
    seen.add(link); fresh++;
  }));
  const week = day(now - 7 * 864e5), cutoff = day(now - C.keep_days * 864e5), out = [];
  Object.values(alerts).forEach(a => {
    a.items.sort((x, y) => (x.date < y.date ? 1 : -1)); if (!a.verified) a.items = a.items.slice(0, 12);
    a.last = a.items.length ? (a.items[0].date > (a.last || '') ? a.items[0].date : a.last) : a.last || a.first;
    if (a.last < cutoff && !a.active) return;
    const recent = new Set(a.items.filter(i => i.date >= week && i.source).map(i => i.source));
    a.tier = a.verified || a.items.some(i => i.official) ? 'official' : recent.size >= 3 ? 'confirmed' : C.priority.includes(a.disease) ? 'priority' : 'news';
    a.sources_7d = recent.size; a.important = a.tier !== 'news';
    if (!a.verified && a.items.length) a.status = 'Latest report: ' + a.items[0].title;
    out.push(a);
  });
  out.sort((x, y) => (RANK[x.tier] - RANK[y.tier]) || (x.last < y.last ? 1 : -1));
  res.setHeader('Cache-Control', 'public, s-maxage=1800, stale-while-revalidate=3600');
  res.status(200).json({ updated: new Date(now).toISOString().slice(0, 16) + 'Z', keep_days: C.keep_days, live: true, fresh, saved_updated: saved.updated,
    source: 'Google News search of Indian news and official statements, read live (cached 30 minutes); saved history from tools/fetch_alerts.py', alerts: out });
};
