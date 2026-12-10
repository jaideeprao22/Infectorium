# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Current outbreak alerts for India, within hours instead of weeks.
# IDSP weekly reports arrive weeks late and WHO posts after a country notifies it, so this job reads news and official
# statements every 3 hours (Google News search, which carries PIB, state health departments and newspapers), keeps the
# headlines that name an infectious disease, an outbreak word and an Indian district or state, and groups them into one
# alert per disease and place, ranked automatically: official (an official body published it), confirmed (3 or more
# outlets in 7 days), priority (a high-risk disease) or news. countries/IN/reference/alerts_manual.json can add detail by hand.
import csv, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

ROOT = os.path.join(os.path.dirname(__file__), '..')
OUT = os.path.join(ROOT, 'site', 'data', 'alerts_IND.json')
MANUAL = os.path.join(ROOT, 'countries', 'IN', 'reference', 'alerts_manual.json')
KEEP_DAYS = 30

DISEASES = {  # canonical name: words that name it in a headline
    'Nipah': ['nipah'], 'Cholera': ['cholera'], 'Dengue': ['dengue'], 'Chikungunya': ['chikungunya'], 'Malaria': ['malaria'],
    'Zika': ['zika'], 'Japanese encephalitis': ['japanese encephalitis'], 'Acute encephalitis syndrome': ['acute encephalitis', 'aes ', 'chandipura'],
    'Bird flu (H5N1)': ['bird flu', 'avian influenza', 'h5n1'], 'Influenza': ['h1n1', 'swine flu', 'h3n2', 'influenza'],
    'Measles': ['measles'], 'Diphtheria': ['diphtheria'], 'Mpox': ['mpox', 'monkeypox'], 'Scrub typhus': ['scrub typhus'],
    'Leptospirosis': ['leptospirosis'], 'Hepatitis A or E': ['hepatitis a', 'hepatitis e', 'jaundice outbreak', 'jaundice cases'],
    'Typhoid': ['typhoid'], 'Diarrhoea': ['diarrhoea', 'diarrhea', 'gastroenteritis', 'food poisoning'], 'Anthrax': ['anthrax'],
    'Kyasanur forest disease': ['kyasanur', 'monkey fever'], 'Rabies': ['rabies'], 'Meningitis': ['meningitis'],
    'Plague': ['plague'], 'Ebola': ['ebola'], 'Covid-19': ['covid', 'coronavirus'], 'Amoebic meningoencephalitis': ['amoebic', 'naegleria'],
    'West Nile fever': ['west nile'], 'Brucellosis': ['brucellosis'], 'Mumps': ['mumps'], 'Chickenpox': ['chickenpox'],
}
EVENT = re.compile(r'\b(outbreak|cases?|deaths?|died|dies|dead|positive|confirmed|suspected|alert|cluster|spread|infections?|patients?|hospitali[sz]ed|quarantine|containment|toll)\b', re.I)
QUERIES = [
    'Nipah OR cholera OR "bird flu" OR "avian influenza" OR anthrax OR diphtheria OR mpox India when:7d',
    'dengue OR chikungunya OR malaria OR "scrub typhus" OR leptospirosis outbreak India when:7d',
    '"Japanese encephalitis" OR "acute encephalitis" OR Chandipura OR "Kyasanur" OR "monkey fever" OR meningitis India when:7d',
    'measles OR "jaundice outbreak" OR "hepatitis A" OR typhoid OR "food poisoning" OR diarrhoea outbreak India when:7d',
    'outbreak village "health department" India when:7d',
    'site:pib.gov.in outbreak OR Nipah OR virus when:7d',
    'site:pib.gov.in cholera OR "bird flu" OR dengue OR measles OR "health ministry" outbreak when:14d',
    'site:mohfw.gov.in OR site:ncdc.mohfw.gov.in outbreak OR alert when:30d',
    'site:who.int India outbreak when:30d',
    '"health department" confirms cases village India when:3d',
    '"Collector" OR "DMHO" OR "district medical" outbreak cases village when:3d',
]
# official only by who published it, never by words in a newspaper headline
OFFICIAL = re.compile(r'(press information bureau|\bpib\b|ministry of health|mohfw|\bncdc\b|\bicmr\b|world health organi[sz]ation|\bwho\b|government of|govt\. of|health department|directorate of|\.gov\.in|\.nic\.in)', re.I)
PRIORITY = {'Nipah', 'Cholera', 'Bird flu (H5N1)', 'Anthrax', 'Plague', 'Ebola', 'Mpox', 'Diphtheria', 'Kyasanur forest disease',
            'Acute encephalitis syndrome', 'Japanese encephalitis', 'Amoebic meningoencephalitis', 'Zika', 'Measles', 'Meningitis', 'West Nile fever'}
EXCLUDE = re.compile(r'reliv|memor|anxiet|explainer|what is|what to know|symptoms|outbreak risk|risk as|study finds|icar study', re.I)
ADVISORY = re.compile(r'\b(advisory|advisories|precaution|precautions|guidelines|prepared|preparedness|on alert|high alert|issues alert|vigil)\b', re.I)
TIER_RANK = {'official': 0, 'confirmed': 1, 'priority': 2, 'news': 3}


def places():
    """District and state names with coordinates, from the outbreak table's own gazetteer.
    A district name can appear under more than one state (typing slips in the reports, and Telangana's districts were
    in Andhra Pradesh before 2014), so every entry is kept with its outbreak count and the right one is chosen per headline."""
    dist, states = {}, {}
    for r in csv.DictReader(open(os.path.join(ROOT, 'countries', 'IN', 'data', 'district_points_v0.1.csv'))):
        if not r['lat'] or not r['state']:
            continue
        lat, lon = float(r['lat']), float(r['lon'])
        states.setdefault(r['state'], []).append((lat, lon))
        name = r['district_as_written'].strip()
        if len(name) >= 4 and name.lower() not in ('north', 'south', 'east', 'west', 'central', 'city', 'rural', 'urban'):
            dist.setdefault(name.lower(), []).append((name, r['state'], lat, lon, int(r['outbreaks'] or 0)))
    st = {s: (sum(p[0] for p in v) / len(v), sum(p[1] for p in v) / len(v)) for s, v in states.items()}
    return dist, st


def pick(entries, named_states):
    """The gazetteer entry for a district: the state the headline names, else Telangana over Andhra Pradesh, else the most reported."""
    c = [e for e in entries if e[1] in named_states] or entries
    ts = [e for e in c if e[1] == 'Telangana']
    if ts and any(e[1] == 'Andhra Pradesh' for e in c):
        return ts[0]
    return max(c, key=lambda e: e[4])


def fetch(q):
    url = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': 'en-IN', 'gl': 'IN', 'ceid': 'IN:en'})
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Infectorium alerts; +https://infectorium.jaideeprao.com)'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return ET.fromstring(r.read())
        except Exception as e:
            print('fetch failed', q[:40], e, file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    return None


def main():
    dist, st = places()
    names = sorted(dist, key=len, reverse=True)
    dist_re = re.compile(r'\b(' + '|'.join(re.escape(n) for n in names) + r')\b', re.I)
    state_re = re.compile(r'\b(' + '|'.join(re.escape(s) for s in sorted(st, key=len, reverse=True)) + r')\b', re.I)
    now = datetime.now(timezone.utc)
    old = {}
    if os.path.exists(OUT):
        for a in json.load(open(OUT)).get('alerts', []):
            if not a.get('verified'):
                old[a['key']] = a
    seen_links = {i['url'] for a in old.values() for i in a['items']}
    manual_now = json.load(open(MANUAL)) if os.path.exists(MANUAL) else []
    got = 0
    for q in QUERIES:
        root = fetch(q)
        if root is None:
            continue
        for it in root.iter('item'):
            title = (it.findtext('title') or '').strip()
            link = (it.findtext('link') or '').strip()
            src = (it.findtext('source') or '').strip()
            if src and title.endswith(' - ' + src):
                title = title[: -len(' - ' + src)].strip()  # the outlet's name is not a place
            try:
                when = parsedate_to_datetime(it.findtext('pubDate'))
            except Exception:
                continue
            if when < now - timedelta(days=KEEP_DAYS) or link in seen_links:
                continue
            text = ' ' + title.lower() + ' '
            dis = next((d for d, ws in DISEASES.items() if any(w in text for w in ws)), None)
            if not dis or not EVENT.search(title) or EXCLUDE.search(text):
                continue
            named = [next(k for k in st if k.lower() == x.lower()) for x in dict.fromkeys(g.lower() for g in state_re.findall(title))]
            m = dist_re.search(title)
            if m:
                name, state, lat, lon, _ = pick(dist[m.group(1).lower()], named)
                place, level = f'{name}, {state}', 'district'
                v = next((a for a in manual_now if a['disease'] == dis and a['place'].endswith(', ' + state)), None)
                if v and v['place'] != place and not re.search(r'\b(positive|suspected|cases?|deaths?|died|toll|quarantin)', text):
                    place, lat, lon = v['place'], v['lat'], v['lon']  # an advisory or lab in another town of the same state joins the open alert
            else:
                if not named or ADVISORY.search(title):
                    continue  # a state-wide advisory or precaution is not an outbreak in that state
                # an advisory in one state about cases in another belongs to the state with the cases
                state = next((x for x in named if any(a['disease'] == dis and a['place'].endswith(x) for a in list(old.values()) + manual_now)), named[-1] if len(named) > 1 else named[0])
                (lat, lon), place, level = st[state], state, 'state'
                home = next((a for a in manual_now + list(old.values()) if a['disease'] == dis and a['level'] == 'district' and a['place'].endswith(', ' + state)), None)
                if home:  # fold state-level news into the district alert already open in that state
                    place, level, lat, lon = home['place'], 'district', home['lat'], home['lon']
            key = f'{dis}|{place}'
            a = old.setdefault(key, {'key': key, 'disease': dis, 'place': place, 'level': level, 'lat': round(lat, 3), 'lon': round(lon, 3),
                                     'verified': False, 'first': when.strftime('%Y-%m-%d'), 'items': []})
            a['items'].append({'title': title, 'source': src, 'date': when.strftime('%Y-%m-%d'), 'url': link,
                               'official': bool(OFFICIAL.search(src))})
            a['first'] = min(a['first'], when.strftime('%Y-%m-%d'))
            seen_links.add(link)
            got += 1
    for k in [k for k, a in old.items() if a['level'] == 'state']:
        old[k]['items'] = [i for i in old[k]['items'] if not ADVISORY.search(i['title'])]
        if not old[k]['items']:
            del old[k]
    cfg = {'diseases': DISEASES, 'event': EVENT.pattern, 'exclude': EXCLUDE.pattern, 'advisory': ADVISORY.pattern, 'official': OFFICIAL.pattern,
           'priority': sorted(PRIORITY), 'queries': QUERIES, 'keep_days': KEEP_DAYS}
    json.dump({'config': cfg, 'dist': dist, 'states': {k: [round(v[0], 3), round(v[1], 3)] for k, v in st.items()}},
              open(os.path.join(ROOT, 'site', 'data', 'gazetteer_IND.json'), 'w'), separators=(',', ':'))
    cutoff = (now - timedelta(days=KEEP_DAYS)).strftime('%Y-%m-%d')
    alerts = []
    for a in old.values():
        a['items'] = sorted(a['items'], key=lambda i: i['date'], reverse=True)[:12]
        a['last'] = a['items'][0]['date'] if a['items'] else a['first']
        if a['last'] >= cutoff:
            alerts.append(a)
    manual = json.load(open(MANUAL)) if os.path.exists(MANUAL) else []
    for m in manual:
        if m.get('last', m.get('first', '')) >= cutoff or m.get('active'):
            m = dict(m, verified=True, key=f"{m['disease']}|{m['place']}")
            news = next((a for a in alerts if a['disease'] == m['disease'] and a['place'] == m['place']), None)
            if news:  # fold matching news into the verified alert
                alerts.remove(news)
                urls = {i['url'] for i in m['items']}
                m['items'] = m['items'] + [i for i in news['items'] if i['url'] not in urls][:8]
                m['last'] = max(m.get('last', ''), news['last'])
            alerts.append(m)
    week = (now - timedelta(days=7)).strftime('%Y-%m-%d')
    for a in alerts:
        recent = {i['source'] for i in a['items'] if i['date'] >= week and i['source']}
        if not a.get('verified'):
            for i in a['items']:
                i['official'] = bool(OFFICIAL.search(i.get('source', '')))
        if a.get('verified') or any(i.get('official') for i in a['items']):
            a['tier'] = 'official'
        elif len(recent) >= 3:
            a['tier'] = 'confirmed'
        elif a['disease'] in PRIORITY:
            a['tier'] = 'priority'
        else:
            a['tier'] = 'news'
        a['sources_7d'] = len(recent)
        a['important'] = a['tier'] != 'news'
        if not a.get('status') and a['items']:
            a['status'] = 'Latest report: ' + a['items'][0]['title']
    alerts.sort(key=lambda a: a['last'], reverse=True)
    alerts.sort(key=lambda a: TIER_RANK[a['tier']])
    res = {'updated': now.strftime('%Y-%m-%dT%H:%MZ'), 'keep_days': KEEP_DAYS,
           'source': 'Google News search of Indian news and official statements, read every 3 hours; verified alerts entered from official statements',
           'alerts': alerts}
    json.dump(res, open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
    print('new headlines', got, '| alerts', len(alerts), '| by tier', {t: sum(a['tier'] == t for a in alerts) for t in TIER_RANK})


if __name__ == '__main__':
    main()
