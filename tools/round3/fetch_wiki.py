# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Daily Wikipedia page views (user agents) since July 2015 for disease articles in 11 Indian-language Wikipedias and English.
import os, json, urllib.parse, datetime
from common import get, DER

TOPICS = {'dengue': 'Dengue fever', 'malaria': 'Malaria', 'chikungunya': 'Chikungunya', 'scrub_typhus': 'Scrub typhus', 'leptospirosis': 'Leptospirosis',
          'cholera': 'Cholera', 'hepatitis_a': 'Hepatitis A', 'typhoid': 'Typhoid fever', 'japanese_encephalitis': 'Japanese encephalitis', 'measles': 'Measles', 'mumps': 'Mumps'}
LANGS = ['hi', 'te', 'ta', 'ml', 'kn', 'mr', 'bn', 'gu', 'or', 'pa', 'as', 'en']
end = (datetime.date.today() - datetime.timedelta(days=1)).strftime('%Y%m%d')
out = {'end': end, 'series': {}}
for key, en in TOPICS.items():
    w = get('https://www.wikidata.org/w/api.php?' + urllib.parse.urlencode({'action': 'wbgetentities', 'sites': 'enwiki', 'titles': en, 'props': 'sitelinks', 'format': 'json'}))
    ent = next(iter((w or {}).get('entities', {}).values()), {})
    links = ent.get('sitelinks', {})
    for lg in LANGS:
        sl = links.get(f'{lg}wiki')
        if not sl:
            continue
        title = urllib.parse.quote(sl['title'].replace(' ', '_'), safe='')
        j = get(f'https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{lg}.wikipedia/all-access/user/{title}/daily/20150701/{end}')
        if j and j.get('items'):
            out['series'][f'{key}|{lg}'] = {'title': sl['title'], 'v': {i['timestamp'][:8]: i['views'] for i in j['items']}}
json.dump(out, open(os.path.join(DER, 'wiki_pageviews.json'), 'w'), separators=(',', ':'))
print(len(out['series']), 'series')
