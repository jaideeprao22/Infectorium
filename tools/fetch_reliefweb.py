# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Reads ReliefWeb (UN OCHA) every 6 hours and writes site/data/reliefweb.json for the globe:
#   1. every humanitarian crisis ReliefWeb lists as current or on alert, worldwide;
#   2. every crisis ReliefWeb has recorded for India (epidemics, floods, cyclones and the rest);
#   3. the latest reports about India, and the latest outbreak reports worldwide (titles naming an outbreak or disease).
# ReliefWeb asks every caller to send an approved appname; this one was approved for Infectorium on 8 Dec 2026.
import json, os, sys, time, urllib.request, urllib.error

APP = os.environ.get('RELIEFWEB_APPNAME', 'clinoble-infectorium-k7q3x')
API = 'https://api.reliefweb.int/v2/'
OUT = os.path.join(os.path.dirname(__file__), '..', 'site', 'data', 'reliefweb.json')


def call(kind, body):
    url = f'{API}{kind}?appname={APP}'
    data = json.dumps(body).encode()
    for attempt in range(5):
        req = urllib.request.Request(url, data=data, method='POST', headers={
            'Content-Type': 'application/json', 'Accept': 'application/json',
            'User-Agent': f'Infectorium/1.2 (+https://infectorium.jaideeprao.com; appname {APP})'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                if r.status == 200 and raw:
                    return json.loads(raw)
                print(f'{kind}: HTTP {r.status}, {len(raw)} bytes, retrying', file=sys.stderr)
        except urllib.error.HTTPError as e:
            print(f'{kind}: HTTP {e.code} {e.read()[:300]!r}', file=sys.stderr)
        except Exception as e:  # network
            print(f'{kind}: {e}', file=sys.stderr)
        time.sleep(10 * (attempt + 1))
    raise SystemExit(f'ReliefWeb {kind} failed after 5 tries')


def page_all(kind, body, cap):
    out, offset = [], 0
    while offset < cap:
        b = dict(body, limit=min(1000, cap - offset), offset=offset)
        j = call(kind, b)
        rows = j.get('data', [])
        out += rows
        if len(rows) < b['limit']:
            break
        offset += len(rows)
        time.sleep(1)
    return out


def g(d, path, default=None):
    for k in path.split('.'):
        if isinstance(d, list):
            d = d[0] if d else None
        if not isinstance(d, dict):
            return default
        d = d.get(k)
    return default if d is None else d


def disaster(row):
    f = row.get('fields', {})
    pc = f.get('primary_country') or {}
    loc = pc.get('location') or {}
    return {
        'id': row.get('id'), 'name': f.get('name', ''), 'status': f.get('status', ''), 'glide': f.get('glide', ''),
        'type': g(f, 'primary_type.name') or g(f, 'type.name', ''), 'types': [t.get('name') for t in f.get('type', []) if t.get('name')],
        'date': str(g(f, 'date.event', ''))[:10], 'country': pc.get('name', ''), 'iso3': pc.get('iso3', ''),
        'lat': loc.get('lat'), 'lon': loc.get('lon'), 'countries': [[c.get('name'), (c.get('location') or {}).get('lat'), (c.get('location') or {}).get('lon')] for c in f.get('country', []) if c.get('name')],
        'url': f.get('url_alias') or f.get('url') or f'https://reliefweb.int/node/{row.get("id")}',
    }


def report(row):
    f = row.get('fields', {})
    return {
        'id': row.get('id'), 'title': f.get('title', ''), 'date': str(g(f, 'date.created', ''))[:10],
        'source': ', '.join(s.get('shortname') or s.get('name', '') for s in f.get('source', [])[:3]),
        'format': g(f, 'format.name', ''), 'types': [t.get('name') for t in f.get('disaster_type', []) if t.get('name')],
        'disasters': [d.get('name') for d in f.get('disaster', []) if d.get('name')][:3],
        'country': g(f, 'primary_country.name', ''),
        'url': f.get('url_alias') or f.get('url') or f'https://reliefweb.int/node/{row.get("id")}',
    }


DIS_FIELDS = {'include': ['name', 'status', 'glide', 'date.event', 'type.name', 'primary_type.name', 'primary_country', 'country', 'url', 'url_alias']}
REP_FIELDS = {'include': ['title', 'date.created', 'source.shortname', 'source.name', 'format.name', 'disaster_type.name',
                          'disaster.name', 'primary_country.name', 'url', 'url_alias']}

world = page_all('disasters', {'filter': {'field': 'status', 'value': ['alert', 'current'], 'operator': 'OR'},
                               'fields': DIS_FIELDS, 'sort': ['date.event:desc']}, 1000)
india = page_all('disasters', {'filter': {'field': 'country.iso3', 'value': 'ind'}, 'fields': DIS_FIELDS, 'sort': ['date.event:desc']}, 2000)
rep_in = page_all('reports', {'filter': {'field': 'primary_country.iso3', 'value': 'ind'}, 'fields': REP_FIELDS, 'sort': ['date.created:desc']}, 120)
DISEASES = ('outbreak OR epidemic OR cholera OR dengue OR measles OR mpox OR monkeypox OR Ebola OR Marburg OR diphtheria OR Nipah OR '
            'malaria OR chikungunya OR Zika OR yellow fever OR meningitis OR polio OR Lassa OR plague OR anthrax OR influenza OR '
            'Oropouche OR hepatitis OR typhoid OR leptospirosis OR encephalitis OR pertussis OR rabies')
rep_epi = page_all('reports', {'query': {'value': f'title:({DISEASES})'}, 'fields': REP_FIELDS, 'sort': ['date.created:desc']}, 150)

res = {
    'updated': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()),
    'source': 'ReliefWeb (UN OCHA), https://reliefweb.int; appname ' + APP,
    'world_current': [disaster(r) for r in world],
    'india_disasters': [disaster(r) for r in india],
    'india_reports': [report(r) for r in rep_in],
    'epidemic_reports': [report(r) for r in rep_epi],
}
if not res['world_current'] and not res['india_disasters']:
    raise SystemExit('ReliefWeb returned nothing; keeping the previous file')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w') as fh:
    json.dump(res, fh, ensure_ascii=False, separators=(',', ':'))
print({k: len(v) for k, v in res.items() if isinstance(v, list)})
