# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# How many outbreaks did IDSP miss? Second source: outbreak investigations published in journals (PubMed, 2009 onward).
# Each paper is reduced to disease + district + year by fixed rules; it counts as "in IDSP" when an IDSP outbreak of the same
# disease is reported from the same district in the same or next year. Two-source capture-recapture (Chapman) is reported
# with its assumptions stated; the headline is the share of published outbreaks that IDSP also reported.
import json, os, re, time, urllib.request, urllib.parse, collections
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OB = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
OUT = os.path.join(ROOT, 'site', 'data', 'missed_IND.json')
CACHE = os.path.join(ROOT, 'countries', 'IN', 'derived', 'outbreak_papers.json')
EU = 'https://eutils.ncbi.nlm.nih.gov/entrez/eutils/'
TERM = '(outbreak[ti] OR outbreaks[ti] OR epidemic[ti] OR "outbreak investigation"[tiab]) AND (India[tiab] OR India[ad]) AND 2009:2026[dp] NOT review[pt]'

SYN = {'Cholera': ['cholera'], 'Dengue': ['dengue'], 'Chikungunya': ['chikungunya'], 'Malaria': ['malaria'], 'Measles': ['measles'], 'Rubella': ['rubella'], 'Mumps': ['mumps'],
       'Chickenpox': ['chickenpox', 'varicella'], 'Hepatitis A': ['hepatitis a'], 'Hepatitis E': ['hepatitis e'], 'Diphtheria': ['diphtheria'], 'Pertussis': ['pertussis', 'whooping cough'],
       'Food poisoning': ['food poisoning', 'foodborne', 'food-borne', 'food borne'], 'Acute diarrhoeal disease': ['diarrhoea', 'diarrhea', 'diarrhoeal', 'diarrheal'],
       'Typhoid or enteric fever': ['typhoid', 'enteric fever'], 'Leptospirosis': ['leptospirosis'], 'Scrub typhus': ['scrub typhus'], 'Japanese encephalitis': ['japanese encephalitis'],
       'Acute encephalitis syndrome': ['acute encephalitis syndrome'], 'Kyasanur forest disease': ['kyasanur'], 'Nipah virus disease': ['nipah'], 'Zika': ['zika'], 'Anthrax': ['anthrax'],
       'Shigellosis': ['shigell'], 'Influenza': ['influenza', 'h1n1'], 'Crimean-Congo haemorrhagic fever': ['crimean'], 'Chandipura virus disease': ['chandipura'], 'Rabies or animal bite': ['rabies'],
       'Hand, foot and mouth disease': ['hand, foot', 'hand foot and mouth'], 'Brucellosis': ['brucell'], 'Mushroom poisoning': ['mushroom'], 'Viral hepatitis': ['viral hepatitis', 'jaundice']}


def get(url):
    for k in range(5):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except Exception:
            time.sleep(3 * (k + 1))
    return b''


def fetch():
    if os.path.exists(CACHE):
        return json.load(open(CACHE))
    j = json.loads(get(EU + 'esearch.fcgi?' + urllib.parse.urlencode({'db': 'pubmed', 'term': TERM, 'retmax': 5000, 'retmode': 'json'})))
    ids = j['esearchresult']['idlist']
    papers = []
    for k in range(0, len(ids), 200):
        x = ET.fromstring(get(EU + 'efetch.fcgi?' + urllib.parse.urlencode({'db': 'pubmed', 'id': ','.join(ids[k:k + 200]), 'retmode': 'xml'})))
        for a in x.findall('.//PubmedArticle'):
            t = ''.join(a.find('.//ArticleTitle').itertext()) if a.find('.//ArticleTitle') is not None else ''
            ab = ' '.join(''.join(e.itertext()) for e in a.findall('.//AbstractText'))
            y = a.findtext('.//PubDate/Year') or (a.findtext('.//PubDate/MedlineDate') or '')[:4]
            papers.append({'pmid': a.findtext('.//PMID'), 'title': t, 'abstract': ab, 'year': y})
        time.sleep(0.4)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    json.dump(papers, open(CACHE, 'w'))
    return papers


def main():
    papers = fetch()
    D, S = OB['diseases'], OB['states']
    dists = {}
    for r in OB['rows']:
        if r[14] and len(r[1]) >= 4:
            dists.setdefault(r[1].lower(), set()).add(S[r[0]])
    dist_re = sorted(dists, key=len, reverse=True)
    idsp = collections.defaultdict(set)  # (disease, district) -> years
    for r in OB['rows']:
        idsp[(D[r[2]], r[1].lower())].add(r[7])
    STOP = {'central', 'north', 'south', 'east', 'west', 'city', 'urban', 'rural', 'district', 'state', 'india', 'eastern', 'western', 'northern', 'southern', 'middle', 'upper', 'lower', 'nagar', 'medical', 'college'}
    ANIMAL = re.compile(r'\b(cow|cows|cattle|bovine|ruminant|poultry|chicken|birds?|avian|dogs?|canine|animals?|livestock|swine|pigs?|goats?|sheep|buffalo|camels?|elephants?|horses?|equine|bats?|monkeys?|macaques?|fish|shrimp)\b')
    st_of = {}
    for r in OB['rows']:
        st_of.setdefault(r[1].lower(), S[r[0]])
    idsp_state = collections.defaultdict(set)
    for r in OB['rows']:
        idsp_state[(D[r[2]], S[r[0]])].add(r[7])
    GROUP = {'Hepatitis A': ['Viral hepatitis', 'Hepatitis E'], 'Hepatitis E': ['Viral hepatitis', 'Hepatitis A'], 'Viral hepatitis': ['Hepatitis A', 'Hepatitis E'],
             'Acute diarrhoeal disease': ['Cholera', 'Food poisoning', 'Acute gastroenteritis'], 'Cholera': ['Acute diarrhoeal disease'], 'Food poisoning': ['Acute diarrhoeal disease', 'Acute gastroenteritis'],
             'Japanese encephalitis': ['Acute encephalitis syndrome'], 'Acute encephalitis syndrome': ['Japanese encephalitis'], 'Influenza': []}
    recs = []
    for p in papers:
        tl = p['title'].lower()
        text = (p['title'] + ' ' + p['abstract']).lower()
        if re.match(r'(correction|corrigendum|erratum|retraction)', tl) or ANIMAL.search(tl) or re.search(r'\b20\d\d\s*[-–]\s*(20)?\d\d\b', tl) or not re.search(r'outbreak|epidemic', tl):
            continue
        dis = [d for d, ws in SYN.items() if any(w in tl for w in ws)]
        if not dis:
            continue
        dd = next((d for d in dist_re if d not in STOP and len(d) >= 5 and re.search(r'\b' + re.escape(d) + r'\b', text)), None)
        ty = [int(y) for y in re.findall(r'\b(20[0-2]\d)\b', tl)]
        ay = [int(y) for y in re.findall(r'\b(20[0-2]\d)\b', p['abstract'][:400])]
        try:
            py = int(p['year'])
        except Exception:
            py = None
        oy = ty[0] if ty else (ay[0] if ay else (py - 1 if py else None))
        if not oy or oy < 2009 or oy > 2026 or not dd:
            continue
        state = st_of.get(dd)
        alts = dis + sum((GROUP.get(d, []) for d in dis), [])
        strict = any(any(abs(y - oy) <= 1 for y in idsp.get((d, dd), ())) for d in alts)
        loose = strict or any(any(abs(y - oy) <= 1 for y in idsp_state.get((d, state), ())) for d in alts)
        recs.append({'pmid': p['pmid'], 'title': p['title'][:200], 'disease': dis[0], 'district': dd.title(), 'state': state, 'year': oy, 'in_idsp': strict, 'in_idsp_state': loose})
    # one record per disease-district-year
    uniq = {}
    for r in recs:
        uniq.setdefault((r['disease'], r['district'], r['year']), r)
    recs = list(uniq.values())
    n2, m = len(recs), sum(r['in_idsp'] for r in recs)
    m_state = sum(r['in_idsp_state'] for r in recs)
    by_d = collections.defaultdict(lambda: [0, 0])
    for r in recs:
        by_d[r['disease']][0] += 1; by_d[r['disease']][1] += r['in_idsp']
    # IDSP outbreaks of the same diseases in the same years (the first source)
    years = {r['year'] for r in recs}
    dis_set = {r['disease'] for r in recs}
    n1 = sum(1 for r in OB['rows'] if D[r[2]] in dis_set and r[7] in years)
    chapman = (n1 + 1) * (n2 + 1) / (m + 1) - 1 if n2 else None
    res = {'papers_searched': len(papers), 'published_outbreaks': n2, 'also_in_idsp': m, 'share_in_idsp': round(m / n2 * 100, 1) if n2 else None, 'also_in_idsp_state': m_state, 'share_in_idsp_state': round(m_state / n2 * 100, 1) if n2 else None,
           'idsp_same_diseases_years': n1, 'chapman_total': round(chapman) if chapman else None,
           'by_disease': sorted([[d, v[0], v[1]] for d, v in by_d.items()], key=lambda x: -x[1]), 'records': sorted(recs, key=lambda r: -r['year']), 'term': TERM}
    json.dump(res, open(OUT, 'w'), separators=(',', ':'))
    print(f"papers {len(papers)}; outbreaks placed {n2}; in IDSP {m} ({res['share_in_idsp']}%); same state {m_state} ({res['share_in_idsp_state']}%); IDSP n1 {n1}; Chapman {res['chapman_total']}")
    print(res['by_disease'][:12])


if __name__ == '__main__':
    main()
