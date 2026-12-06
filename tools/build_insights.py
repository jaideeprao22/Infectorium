# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Builds site/data/insights_IND.json from the IDSP outbreak table, Census 2011 and NFHS-5:
#   unusual   - recent outbreaks that are new or out of season for their place
#   silent    - districts that reported regularly and then stopped, and census districts never matched to a report
#   delay     - days from outbreak start to report, by state and year
#   rates     - outbreaks and cases per 100,000 people by district (Census 2011)
#   nfhs      - NFHS-5 vaccination, water, sanitation and diarrhoea indicators by district (state value where no district value)
import csv, json, os, re, difflib, statistics, collections, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(ROOT, 'countries', 'IN', 'reference')
OB = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
RAW = list(csv.DictReader(open(os.path.join(ROOT, 'countries', 'IN', 'data', 'idsp_outbreaks_v0.1.csv'), newline='', encoding='utf-8')))
OUT = os.path.join(ROOT, 'site', 'data', 'insights_IND.json')

def norm(s):
    s = (s or '').lower().replace('&', 'and').replace('twenty four', '24').replace('twentyfour', '24')
    for a, b in (('purba ', 'east '), ('paschim ', 'west '), ('uttar ', 'north '), ('dakshin ', 'south '), ('purbi ', 'east '), ('pashchimi ', 'west ')):
        s = s.replace(a, b)
    return re.sub(r'[^a-z0-9]', '', s)
STATE_ALIAS = {'telangana': 'andhrapradesh', 'ladakh': 'jammuandkashmir', 'dadraandnagarhavelianddamananddiu': 'dadraandnagarhaveli',
               'andamanandnicobarisland': 'andamanandnicobarislands', 'nctofdelhi': 'delhi', 'odisha': 'orissa', 'puducherry': 'pondicherry', 'uttarakhand': 'uttaranchal'}
NAME_ALIAS = {'gurugram': 'gurgaon', 'prayagraj': 'allahabad', 'trivandrum': 'thiruvananthapuram', 'bengaluruurban': 'bangalore',
              'mysuru': 'mysore', 'belagavi': 'belgaum', 'kalaburagi': 'gulbarga', 'thirissur': 'thrissur', 'ernakulum': 'ernakulam',
              'burdwan': 'barddhaman', 'bardhaman': 'barddhaman', 'hooghly': 'hugli', 'howrah': 'haora', 'kanpur': 'kanpurnagar', 'eastchamparan': 'eastchamparan',
              'motihari': 'eastchamparan', 'bettiah': 'westchamparan', 'darjeeling': 'darjiling', 'coochbehar': 'kochbihar', 'malda': 'maldah', 'midnapore': 'westmidnapore',
              'paschimmedinipur': 'westmidnapore', 'purbamedinipur': 'eastmidnapore', 'eastmedinipur': 'eastmidnapore', 'westmedinipur': 'westmidnapore'}


def main():
    rows = OB['rows']
    states, dis, groups = OB['states'], OB['diseases'], OB['groups']
    key = lambda r: (round(r[12], 2), round(r[13], 2))
    placed = [r for r in rows if r[14] and r[12] is not None]
    last_y, last_w = max((r[7], r[8]) for r in rows)
    wk = lambda r: r[7] * 53 + r[8]
    last = last_y * 53 + last_w

    # ---------------- unusual: outbreaks in the latest 12 report weeks ----------------
    unusual = []
    for i, r in enumerate(rows):
        if wk(r) <= last - 12:
            continue
        before = [x for x in rows if wk(x) < wk(r)]
        why = []
        if r[14] and not any(x[2] == r[2] and x[14] and key(x) == key(r) for x in before):
            why.append(f'first {dis[r[2]]} outbreak reported from this district since 2009')
        st_prev = [x for x in before if x[0] == r[0] and x[2] == r[2]]
        if not st_prev:
            why.append(f'first {dis[r[2]]} outbreak reported from {states[r[0]]} since 2009')
        elif len(st_prev) >= 20:
            mon = lambda x: (int(x[6][5:7]) - 1) if x[6] and len(x[6]) >= 7 else min(11, (x[8] - 1) * 12 // 53)
            share = sum(1 for x in st_prev if mon(x) == mon(r)) / len(st_prev)
            if share < 0.03:
                why.append(f'{dis[r[2]]} is rare in this month in {states[r[0]]}: {round(share * 100, 1)}% of {len(st_prev)} past outbreaks')
        same = sorted((x[4] or 0) for x in before if x[2] == r[2] and x[4])
        if len(same) >= 50 and (r[4] or 0) > same[int(0.99 * (len(same) - 1))]:
            why.append(f'larger than 99% of past {dis[r[2]]} outbreaks ({r[4]} cases)')
        if why:
            unusual.append({'i': i, 'why': why})

    # ---------------- silent: regular reporters that stopped ----------------
    by = collections.defaultdict(list)
    for r in placed:
        by[key(r)].append(r)
    silent = []
    for k, rs in by.items():
        early = [r for r in rs if r[7] <= 2018]
        late = [r for r in rs if r[7] >= last_y - 3]
        near_late = any(r[7] >= last_y - 3 and abs(r[12] - rs[0][12]) < 0.6 and abs(r[13] - rs[0][13]) < 0.6 and key(r) != k for r in placed)
        if len(early) >= 10 and not late and not near_late:
            silent.append({'n': rs[0][1], 's': states[rs[0][0]], 'lat': rs[0][12], 'lon': rs[0][13], 'early': len(early), 'last': max(r[7] for r in rs)})
    silent.sort(key=lambda o: -o['early'])

    # ---------------- census matching ----------------
    census = list(csv.DictReader(open(os.path.join(REF, 'census2011_districts.csv'), newline='', encoding='utf-8')))
    cen_by_state = collections.defaultdict(list)
    for c in census:
        cen_by_state[norm(c['State name'])].append(c)

    def match(name, state):
        s = norm(state); s = STATE_ALIAS.get(s, s)
        pool = cen_by_state.get(s) or []
        if s == 'andhrapradesh':
            pool = pool + cen_by_state.get('telangana', [])
        n = norm(name); n = NAME_ALIAS.get(n, n)
        names = {norm(c['District name']): c for c in pool}
        if n in names:
            return names[n]
        m = difflib.get_close_matches(n, list(names), n=1, cutoff=0.82)
        return names[m[0]] if m else None

    years = last_y - 2009 + 1
    rates, matched_codes = [], set()
    for k, rs in by.items():
        c = match(rs[0][1], states[rs[0][0]])
        if not c:
            continue
        pop = int(c['Population'])
        matched_codes.add(c['District code'])
        cases = sum(r[4] or 0 for r in rs)
        rates.append({'n': rs[0][1], 's': states[rs[0][0]], 'lat': rs[0][12], 'lon': rs[0][13], 'pop': pop, 'ob': len(rs),
                      'ob100k10y': round(len(rs) / pop * 1e5 * 10 / years, 2), 'cases100k': round(cases / pop * 1e5 / years, 1)})
    rates.sort(key=lambda o: -o['ob100k10y'])
    never = [{'n': c['District name'], 's': c['State name'].title(), 'pop': int(c['Population'])} for c in census if c['District code'] not in matched_codes]
    never.sort(key=lambda o: -o['pop'])

    # ---------------- reporting delay ----------------
    def d(s):
        try:
            return datetime.date.fromisoformat(s)
        except Exception:
            return None
    dl = collections.defaultdict(list)
    for x in RAW:
        a, b = d(x['date_start']), d(x['date_reported'])
        if a and b and 0 <= (b - a).days <= 365:
            dl[(x['state'], x['report_year'])].append((b - a).days)
    by_state = collections.defaultdict(list)
    by_year = collections.defaultdict(list)
    for (s, y), v in dl.items():
        by_state[s] += v
        by_year[y] += v
    delay = {'by_state': sorted([{'s': s, 'median': statistics.median(v), 'n': len(v)} for s, v in by_state.items() if len(v) >= 30], key=lambda o: -o['median']),
             'by_year': sorted([{'y': int(y), 'median': statistics.median(v), 'n': len(v)} for y, v in by_year.items()], key=lambda o: o['y']),
             'n': sum(len(v) for v in by_state.values())}

    # ---------------- NFHS-5 ----------------
    IND = {'vacc': '49. Children age 12-23 months fully vaccinated', 'water': '8. Population living in households with an improved drinking-water source',
           'sanit': '9. Population living in households that use an improved sanitation facility', 'diarr': '61. Prevalence of diarrhoea in the 2 weeks',
           'stunt': '73. Children under 5 years who are stunted'}
    nd = list(csv.DictReader(open(os.path.join(REF, 'nfhs5_districts.csv'), newline='', encoding='utf-8')))
    ns = list(csv.DictReader(open(os.path.join(REF, 'nfhs5_states.csv'), newline='', encoding='utf-8')))
    num = lambda v: float(re.sub(r'[^0-9.]', '', v)) if re.search(r'\d', v or '') else None
    dval = collections.defaultdict(dict)
    for x in nd:
        for k, pre in IND.items():
            if x['Indicator'].startswith(pre):
                dval[(norm(x['State']), norm(x['District']))][k] = num(x['NFHS-5'])
    sval = collections.defaultdict(dict)
    for x in ns:
        for k, pre in IND.items():
            if x['indicator'].startswith(pre.split('. ', 1)[1][:40]) or x['indicator'].startswith(pre):
                sval[norm(x['state'])][k] = num(x['nfhs5_total'])
    nfhs = []
    for k, rs in by.items():
        st, nm = norm(states[rs[0][0]]), norm(rs[0][1])
        cand = [dk for dk in dval if dk[0] == st or STATE_ALIAS.get(dk[0]) == st or dk[0] == STATE_ALIAS.get(st)]
        hit = None
        if cand:
            m = difflib.get_close_matches(NAME_ALIAS.get(nm, nm), [c[1] for c in cand], n=1, cutoff=0.82)
            if m:
                hit = [c for c in cand if c[1] == m[0]][0]
        v = dict(dval[hit]) if hit else {}
        sv = sval.get(st) or sval.get(STATE_ALIAS.get(st, ''), {})
        level = 'district' if v else 'state'
        for kk in IND:
            if v.get(kk) is None and sv.get(kk) is not None:
                v[kk] = sv[kk]
        if v:
            nfhs.append({'n': rs[0][1], 's': states[rs[0][0]], 'lat': rs[0][12], 'lon': rs[0][13], 'level': level, **v})

    res = {'built': datetime.date.today().isoformat(), 'last_report': f'{last_y} week {last_w}', 'unusual': unusual, 'silent': silent,
           'never': never, 'delay': delay, 'rates': rates, 'nfhs': nfhs,
           'notes': {'census_districts': len(census), 'census_matched': len(matched_codes), 'mapped_districts': len(by),
                     'nfhs_district_level': sum(1 for x in nfhs if x['level'] == 'district')}}
    json.dump(res, open(OUT, 'w'), separators=(',', ':'))
    print(f"unusual {len(unusual)} of recent; silent {len(silent)}; census matched {len(matched_codes)}/{len(census)}; never matched {len(never)}; "
          f"rates {len(rates)}; nfhs {len(nfhs)} ({res['notes']['nfhs_district_level']} district-level); delay n={delay['n']}")


if __name__ == '__main__':
    main()
