# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Builds site/data/patterns_IND.json from the IDSP outbreak table:
#   tags      - setting and source of each outbreak, read from the investigation notes by fixed keyword rules
#   follows   - disease pairs where B is reported in the same district within 1-8 weeks after A more often than expected
#   trends    - each disease's share of all reports by period, states reporting, peak month, and spread to new states
import csv, json, os, re, collections, math

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OB = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
RAW = {x['outbreak_id']: x for x in csv.DictReader(open(os.path.join(ROOT, 'countries', 'IN', 'data', 'idsp_outbreaks_v0.1.csv'), newline='', encoding='utf-8'))}
OUT = os.path.join(ROOT, 'site', 'data', 'patterns_IND.json')

# setting: where people were exposed; source: what carried it. Word-boundary keyword rules, checked by reading samples.
SETTINGS = {
    'wedding or feast': r'marriage|wedding|feast|function|ceremony|party|bhandara|langar|celebration|reception|dinner',
    'school or hostel': r'hostel|school|mid[- ]?day meal|anganwadi|ashram|madrasa|college|student',
    'religious place or fair': r'temple|mela|fair|festival|pilgrim|prasad|church|mosque|dargah|jatra|yatra',
    'hotel or eatery': r'hotel|restaurant|dhaba|canteen|eatery|street food|food stall|mess\b',
    'institution': r'prison|jail|orphanage|old age home|shelter home|hospital ward|camp\b|barrack',
    'workplace': r'factory|mill\b|labou?r(er)? camp|workers|construction site|mine\b',
}
SOURCES = {
    'piped water leak': r'pipe ?line|leak|leakage|broken pipe|damaged pipe',
    'well, borewell or tank': r'\bwell\b|borewell|bore well|hand ?pump|tube ?well|tank|pond|open water source',
    'contaminated water (unspecified)': r'contaminated water|unsafe water|drinking water|water borne|waterborne',
    'contaminated food': r'contaminated food|consumption of food|food poisoning|stale|leftover|food items?',
    'milk or sweets': r'\bmilk\b|curd|sweet|kheer|ice ?cream|paneer|khoa',
    'meat or fish': r'\bmeat\b|chicken|mutton|\bfish\b|beef|pork|egg',
    'wild mushrooms or plants': r'mushroom|jatropha|datura|wild plant|poisonous',
    'mosquito breeding': r'larva|larvae|breeding|aedes|anopheles|container|stagnant',
    'animal contact': r'\bdog\b|animal bite|rat\b|rodent|cattle|pig\b|monkey|bat\b|bird|poultry|tick',
    'flood or heavy rain': r'flood|heavy rain|water logging|waterlogging|inundat',
}


def tag(text):
    t = ' ' + (text or '').lower() + ' '
    return [k for k, p in SETTINGS.items() if re.search(p, t)], [k for k, p in SOURCES.items() if re.search(p, t)]


def main():
    rows, D, S = OB['rows'], OB['diseases'], OB['states']
    # ---------------- tags ----------------
    st_names, so_names = list(SETTINGS), list(SOURCES)
    tags, cnt_st, cnt_so, with_notes = {}, collections.Counter(), collections.Counter(), 0
    by_dis_so = collections.defaultdict(collections.Counter)
    for i, r in enumerate(rows):
        raw = RAW.get(r[11])
        if not raw or not raw['comments']:
            continue
        with_notes += 1
        a, b = tag(raw['comments'])
        if a or b:
            tags[i] = [[st_names.index(x) for x in a], [so_names.index(x) for x in b]]
            cnt_st.update(a); cnt_so.update(b)
            for x in b:
                by_dis_so[D[r[2]]][x] += 1

    # ---------------- what follows what ----------------
    wk = lambda r: r[7] * 52 + min(r[8], 52)
    key = lambda r: (round(r[12], 2), round(r[13], 2))
    dist = collections.defaultdict(list)
    for r in rows:
        if r[14]:
            dist[key(r)].append((wk(r), r[2]))
    # each A outbreak: B in the same district in the 8 weeks after, against B in the 8 weeks before (controls season and slow trends)
    skip = {D.index(x) for x in ('Other or unclassified', 'Fever, cause unspecified') if x in D}
    aft, bef, base_n = collections.Counter(), collections.Counter(), collections.Counter()
    for k, ev in dist.items():
        weeks_of = collections.defaultdict(set)
        for w, d in ev:
            weeks_of[d].add(w)
        for a, wa in weeks_of.items():
            for b, wb in weeks_of.items():
                if a == b or a in skip or b in skip:
                    continue
                for x in wa:
                    base_n[(a, b)] += 1
                    if any(x < y <= x + 8 for y in wb):
                        aft[(a, b)] += 1
                    if any(x - 8 <= y < x for y in wb):
                        bef[(a, b)] += 1
    follows, tested = [], 0
    for (a, b), o in aft.items():
        e = bef[(a, b)]
        n = o + e
        if n >= 30:
            tested += 1
            follows.append({'a': D[a], 'b': D[b], 'after': o, 'before': e, 'z': round((o - n / 2) / math.sqrt(n / 4), 2), 'of': base_n[(a, b)]})
    follows.sort(key=lambda x: -x['z'])
    follows = follows[:15]
    z_needed = round(math.sqrt(2) * 3.29, 2) if tested else None  # rough Bonferroni bar for ~1000+ tests at alpha 0.05 (one-sided z about 3.9)

    # ---------------- trends ----------------
    years = sorted({r[7] for r in rows})
    tot = collections.Counter(r[7] for r in rows)
    trends = []
    for d in range(len(D)):
        rs = [r for r in rows if r[2] == d]
        if len(rs) < 40:
            continue
        per = collections.Counter(r[7] for r in rs)
        share = {y: per[y] / tot[y] for y in years}
        early = [y for y in years if 2010 <= y <= 2013]
        late = [y for y in years if y >= years[-1] - 3 and y < years[-1] + 1]
        se = sum(per[y] for y in early) / max(1, sum(tot[y] for y in early))
        sl = sum(per[y] for y in late) / max(1, sum(tot[y] for y in late))
        first_state = {}
        for r in sorted(rs, key=lambda r: (r[7], r[8])):
            first_state.setdefault(S[r[0]], r[7])
        new_states = sorted([(s, y) for s, y in first_state.items() if y >= 2018], key=lambda x: x[1])
        mon = collections.Counter((int(r[6][5:7]) - 1) if r[6] and len(r[6]) >= 7 else min(11, (r[8] - 1) * 12 // 52) for r in rs)
        states_per_year = {y: len({r[0] for r in rs if r[7] == y}) for y in years}
        trends.append({'d': D[d], 'n': len(rs), 'share_early': round(se * 100, 2), 'share_late': round(sl * 100, 2),
                       'change': round((sl / se) if se else 0, 2), 'first_year': min(r[7] for r in rs), 'peak_month': mon.most_common(1)[0][0],
                       'states_early': round(sum(states_per_year[y] for y in early) / max(1, len(early)), 1),
                       'states_late': round(sum(states_per_year[y] for y in late) / max(1, len(late)), 1),
                       'new_states_since_2018': new_states, 'by_year': [per[y] for y in years]})
    trends.sort(key=lambda t: -t['change'])

    # ---------------- mass gatherings: outbreaks within 100 km during the event and 4 weeks after, against the same weeks in other years ----------------
    import datetime as dt
    EVENTS = [('Haridwar Kumbh Mela', 29.945, 78.164, '2010-03-01', '2010-04-30', 'Hinduism Today: March/April 2010'),
              ('Prayag (Allahabad) Maha Kumbh', 25.435, 81.846, '2013-01-14', '2013-03-10', 'Kumbh Mela, Wikipedia; held Jan-Mar 2013'),
              ('Nashik-Trimbakeshwar Simhastha', 19.998, 73.790, '2015-08-15', '2015-09-13', 'Hinduism Today: 15 Aug-13 Sep 2015'),
              ('Ujjain Simhastha', 23.179, 75.784, '2016-04-22', '2016-05-25', 'Hinduism Today: 22 Apr-25 May 2016'),
              ('Prayagraj Ardh Kumbh', 25.435, 81.846, '2019-01-15', '2019-03-04', 'Prayag Kumbh Mela, Wikipedia (Jan-Mar 2019)'),
              ('Haridwar Kumbh Mela', 29.945, 78.164, '2021-04-01', '2021-04-30', 'Haridwar Kumbh Mela, Wikipedia: 1-30 April 2021'),
              ('Prayagraj Maha Kumbh', 25.435, 81.846, '2025-01-13', '2025-02-26', 'prayagraj.nic.in: 13 Jan-26 Feb 2025')]
    def rdate(r):
        try:
            return dt.date.fromisoformat(r[6])
        except Exception:
            return dt.date.fromisocalendar(r[7], max(1, min(r[8], 52)), 1)
    near = lambda r, la, lo: r[14] and abs(r[12] - la) < 1.2 and ((r[12] - la) ** 2 + ((r[13] - lo) * math.cos(math.radians(la))) ** 2) ** 0.5 * 111 <= 100
    gatherings = []
    yrs_all = sorted({r[7] for r in rows})
    for name, la, lo, a0, a1, src in EVENTS:
        s0, s1 = dt.date.fromisoformat(a0), dt.date.fromisoformat(a1) + dt.timedelta(weeks=4)
        loc = [r for r in rows if near(r, la, lo)]
        during = [r for r in loc if s0 <= rdate(r) <= s1]
        other = []
        for y in yrs_all:
            if y == s0.year or y > max(yrs_all) - 1:
                continue
            try:
                b0, b1 = s0.replace(year=y), s1.replace(year=y + (s1.year - s0.year))
            except ValueError:
                continue
            other.append(sum(1 for r in loc if b0 <= rdate(r) <= b1))
        base = sum(other) / len(other) if other else 0
        c = collections.Counter(D[r[2]] for r in during)
        gatherings.append({'name': name, 'lat': la, 'lon': lo, 'start': a0, 'end': a1, 'source': src, 'during': len(during),
                           'usual': round(base, 1), 'years_compared': len(other), 'top': c.most_common(5)})

    res = {'settings': st_names, 'sources': so_names, 'tags': tags, 'with_notes': with_notes, 'count_settings': cnt_st, 'count_sources': cnt_so,
           'sources_by_disease': {k: v.most_common(4) for k, v in by_dis_so.items() if sum(v.values()) >= 20},
           'follows': follows, 'follows_tested': tested, 'gatherings': gatherings, 'years': years, 'trends': trends}
    json.dump(res, open(OUT, 'w'), separators=(',', ':'))
    print(f"notes {with_notes}; tagged {len(tags)}; settings {dict(cnt_st)}; sources {dict(cnt_so)}")
    print('follows tested', tested, follows[:5])
    print('gatherings', [(g['name'], g['start'][:4], g['during'], g['usual']) for g in gatherings])
    print('rising', [(t['d'], t['share_early'], t['share_late'], t['change']) for t in trends[:8]])
    print('falling', [(t['d'], t['share_early'], t['share_late'], t['change']) for t in trends[-6:]])


if __name__ == '__main__':
    main()
