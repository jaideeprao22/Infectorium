# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Monthly: runs the saved PubMed searches for records added since the last run and queues new PMIDs for screening.
# Output: countries/IN/literature/new_candidates.csv (module, query, pmid, title, journal, year, found_on). Screening stays by hand.
import json, os, re, csv, time, datetime, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIT = os.path.join(ROOT, 'countries', 'IN', 'literature')
S = json.load(open(os.path.join(LIT, 'searches.json')))
STATE = os.path.join(LIT, 'watch_state.json')
OUT = os.path.join(LIT, 'new_candidates.csv')
EU = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'


def get(url):
    for k in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except Exception:
            time.sleep(3 * (k + 1))
    return {}


def expand(q):
    for k, v in S['macros'].items():
        q = re.sub(r'\b' + k + r'\b', v, q)
    return q


def main():
    st = json.load(open(STATE)) if os.path.exists(STATE) else {'since': '2026/12/01'}
    since, today = st['since'], datetime.date.today().strftime('%Y/%m/%d')
    seen = set()
    if os.path.exists(OUT):
        seen = {(r['module'], r['pmid']) for r in csv.DictReader(open(OUT, newline='', encoding='utf-8'))}
    rows = []
    for mod, qs in S['modules'].items():
        for name, q in qs.items():
            term = expand(q)
            j = get(EU + 'esearch.fcgi?' + urllib.parse.urlencode({'db': 'pubmed', 'term': term, 'datetype': 'edat', 'mindate': since, 'maxdate': today, 'retmax': 500, 'retmode': 'json'}))
            ids = [i for i in j.get('esearchresult', {}).get('idlist', []) if (mod, i) not in seen]
            time.sleep(0.4)
            if not ids:
                continue
            sm = get(EU + 'esummary.fcgi?' + urllib.parse.urlencode({'db': 'pubmed', 'id': ','.join(ids), 'retmode': 'json'})).get('result', {})
            for i in ids:
                m = sm.get(i, {})
                rows.append({'module': mod, 'query': name, 'pmid': i, 'title': m.get('title', ''), 'journal': m.get('fulljournalname', ''), 'year': (m.get('pubdate', '') or '')[:4], 'found_on': today.replace('/', '-')})
                seen.add((mod, i))
            time.sleep(0.4)
    new = not os.path.exists(OUT)
    with open(OUT, 'a', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['module', 'query', 'pmid', 'title', 'journal', 'year', 'found_on'])
        if new:
            w.writeheader()
        w.writerows(rows)
    json.dump({'since': today, 'last_run': today, 'last_added': len(rows)}, open(STATE, 'w'), indent=1)
    print(f'{len(rows)} new records queued since {since}')


if __name__ == '__main__':
    main()
