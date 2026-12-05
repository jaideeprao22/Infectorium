# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
import json, re, csv, sys
from collections import Counter, OrderedDict, defaultdict

src = open('/home/claude/fever/build_v02.py').read()
for name in ('STATES', 'ALIAS', 'ZONE'):
    m = re.search(r'^' + name + r' = .*?(?=^\S|\Z)', src, re.S | re.M); exec(m.group(0))
for fn in ('find_state', 'num', 'period_split'):
    m = re.search(r'^def ' + fn + r'\(.*?(?=^\S|\Z)', src, re.S | re.M); exec(m.group(0))

VER = 'v0.1'
D = '/home/claude/fever/diarr'
OUT = '/home/claude/results'
recs = json.load(open(f'{D}/diarr_records.json'))
ans = {r['id']: r for r in csv.DictReader(open(f'{D}/screen_answers.csv'))}
over = json.load(open(f'{D}/overrides.json'))
DUP = {'27508539': '27508533', '33394294': '33403613', '41034607': '41042471', '41021176': '41042471', '37886599': '38627472'}
MANUAL = {'41068457': 'same Odisha network and year as PMID 41085872 (365 enrolled there, 288 tested here)', '41085872': 'same Odisha network and year as PMID 41068457',
          '41251972': 'same Maharashtra sentinel sites and years as PMID 41266834 (529 children)', '41266834': 'same Maharashtra sentinel sites and years as PMID 41251972 (534 children)',
          '41832515': 'national network total for 2016-2023; site-level papers from the same network are also rows here', '41315096': 'Gujarat and Maharashtra sites of the national network; overlaps the Maharashtra 2020-2023 rows'}

GROUPS = {
 'virus': ['rotavirus', 'rotavirus_c', 'norovirus', 'adenovirus', 'astrovirus', 'sapovirus', 'enterovirus', 'other_virus'],
 'bacterium': ['vibrio_cholerae', 'vibrio_other', 'shigella', 'salmonella', 'campylobacter', 'dec', 'etec', 'epec', 'eaec', 'stec', 'eiec', 'aeromonas', 'plesiomonas', 'c_difficile', 'etbf', 'other_bacteria'],
 'parasite': ['cryptosporidium', 'giardia', 'entamoeba', 'cyclospora', 'cystoisospora', 'microsporidia', 'blastocystis', 'helminths', 'other_parasite'],
 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen'],
}
PG = {p: g for g, ps in GROUPS.items() for p in ps}
ALIASES = {'e_coli': 'dec', 'diarrhoeagenic_e_coli': 'dec', 'diarrheagenic_e_coli': 'dec', 'v_cholerae': 'vibrio_cholerae', 'cholera': 'vibrio_cholerae',
           'rotavirus_a': 'rotavirus', 'group_a_rotavirus': 'rotavirus', 'cryptosporidium_spp': 'cryptosporidium', 'e_histolytica': 'entamoeba',
           'isospora': 'cystoisospora', 'clostridioides_difficile': 'c_difficile', 'clostridium_difficile': 'c_difficile', 'nts': 'salmonella'}


def parse_res(res, size):
    out = []
    for chunk in re.split(r';\s*', res or ''):
        chunk = chunk.strip()
        if not chunk or '=' not in chunk: continue
        name, val = chunk.split('=', 1)
        name = re.sub(r'[^a-z0-9_]', '', name.strip().lower().replace(' ', '_').replace('-', '_').replace('.', '_'))
        notes = re.findall(r'[\(\[]([^\)\]]*)[\)\]]', val)
        val = re.sub(r'[\(\[][^\)\]]*[\)\]]', '', val)
        note = '; '.join(n.strip() for n in notes if n.strip())
        name = ALIASES.get(name, name)
        if name not in PG:
            note = name + ('; ' + note if note else ''); name = 'other_or_unlisted'
        m = re.match(r'\s*([\d.,]+)\s*/\s*([\d,]+)', val)
        if m:
            pos, tst = num(m.group(1)), num(m.group(2))
            if pos is None or tst is None or tst == 0 or pos > tst: continue
            out.append(OrderedDict(pathogen=name, pathogen_group=PG.get(name, 'other'), n_positive=int(round(pos)), n_tested=int(tst), pct=round(100 * pos / tst, 1), count_basis='reported count', note=note))
            continue
        m = re.match(r'\s*([\d.]+)\s*%', val)
        if m:
            p = num(m.group(1))
            if p is None or p > 100: continue
            if size:
                x = p / 100 * size; n = int(round(x))
                basis = 'derived from reported %' if abs(x - n) <= 0.3 else 'approximate: derived from a rounded %'
                out.append(OrderedDict(pathogen=name, pathogen_group=PG.get(name, 'other'), n_positive=n, n_tested=int(size), pct=p, count_basis=basis, note=note))
            else:
                out.append(OrderedDict(pathogen=name, pathogen_group=PG.get(name, 'other'), n_positive=None, n_tested=None, pct=p, count_basis='percentage only', note=note))
    return out


CITY = {'rohtak': 'Haryana', 'bareilly': 'Uttar Pradesh', 'believers church': 'Kerala'}


def region(t):
    t = (t or '').lower()
    if re.search(r'north[\s-]*east', t): return 'North East'
    if 'central' in t: return 'Central'
    if 'north' in t: return 'North'
    if 'south' in t: return 'South'
    if 'east' in t: return 'East'
    if 'west' in t: return 'West'
    if 'india' in t: return 'national or unstated'
    return ''


def meta(pm):
    a = recs.get(pm) or {}
    au = a.get('authors') or []
    fa = (au[0].get('last_name') or au[0].get('collective_name') or '') if au else ''
    yr = (a.get('publication_date') or {}).get('year') or ''
    doi = a.get('doi') or (a.get('identifiers') or {}).get('doi') or ''
    j = (a.get('journal') or {}).get('iso_abbreviation') or ''
    return fa, yr, doi, j, a.get('title') or ''


studies, results, log = [], [], []
inc_rows = []
for pm in sorted(recs, key=lambda p: (meta(p)[1], p)):
    r = dict(ans.get(pm) or {})
    if pm in over: r.update(over[pm])
    fa, yr, doi, j, title = meta(pm)
    base = OrderedDict(pmid=pm, first_author=fa, year=yr, title=title, doi=doi)
    st = r.get('status', '')
    inc = r.get('inc') or ''
    if st not in ('ok', 'read') or not inc:
        log.append(OrderedDict(base, decision='pending: no usable reading', reason=st or 'unread', study_id='', reader_quote='')); continue
    if inc == 'N':
        log.append(OrderedDict(base, decision='set aside', reason=r.get('why') or 'other', study_id='', reader_quote=r.get('quote') or '')); continue
    size = num(r.get('size') or '') if r.get('size') else None
    res = parse_res(r.get('res'), size)
    if not res:
        log.append(OrderedDict(base, decision='set aside', reason='no_counts (no parseable result)', study_id='', reader_quote=r.get('quote') or '')); continue
    inc_rows.append((pm, r, base, res, size, j))

for i, (pm, r, base, res, size, j) in enumerate(inc_rows, 1):
    sid = f'DEI-{i:03d}'
    place = r.get('place') or ''
    state = find_state(place) or find_state(base['title'])
    if not state:
        for city, stt in CITY.items():
            if city in (place + ' ' + base['title']).lower(): state = stt; break
    ps, pe = period_split(r.get('period'))
    flags = json.loads(r['flags']) if (r.get('flags') or '').startswith('[') else [x for x in re.split(r'[;,]\s*', r.get('flags') or '') if x]
    tests = json.loads(r['tests']) if (r.get('tests') or '').startswith('[') else [x for x in re.split(r'[;,]\s*', r.get('tests') or '') if x]
    if r['inc'] == '?': flags.append('inclusion_to_confirm')
    studies.append(OrderedDict(study_id=sid, first_author=base['first_author'], year=base['year'], doi=base['doi'], pmid=pm, journal=j,
        state=state, zone=ZONE.get(state, '') or ('multiple states' if state == 'multiple' else region(place)), place=place, period_start=ps, period_end=pe, age_group=r.get('pop') or '', care=r.get('care') or '',
        n_tested=int(size) if size else '', tests_used='; '.join(tests), flags='; '.join(flags), source='abstract', duplicate_of=DUP.get(pm, ''), overlap_note=MANUAL.get(pm, ''), screening_note=r.get('override', ''), reader_quote=r.get('quote') or ''))
    for x in res: results.append(OrderedDict(study_id=sid, **x))
    log.append(OrderedDict(base, decision='included' + (' - to confirm' if r['inc'] == '?' else ''), reason='', study_id=sid, reader_quote=r.get('quote') or ''))

# possible overlaps: same state, overlapping years, a shared pathogen
yrs = lambda s: (int(s['period_start'][:4]), int(s['period_end'][:4])) if s['period_start'] and s['period_end'] else None
paths = defaultdict(set)
for x in results: paths[x['study_id']].add(x['pathogen'])
ov = defaultdict(list)
for a in range(len(studies)):
    for b in range(a + 1, len(studies)):
        s, t = studies[a], studies[b]
        if not s['state'] or s['state'] != t['state'] or s['state'] == 'multiple': continue
        ys, yt = yrs(s), yrs(t)
        if not ys or not yt or ys[1] < yt[0] or yt[1] < ys[0]: continue
        if not (paths[s['study_id']] & paths[t['study_id']] - {'any_pathogen', 'mixed_infection', 'no_pathogen'}): continue
        if s['first_author'] == t['first_author'] or (s['place'] and s['place'].split(',')[0].strip().lower() == t['place'].split(',')[0].strip().lower()):
            ov[s['study_id']].append(t['study_id']); ov[t['study_id']].append(s['study_id'])
sid_of = {s['pmid']: s['study_id'] for s in studies}
for s in studies:
    if s['duplicate_of']: s['duplicate_of'] = sid_of.get(s['duplicate_of'], 'PMID ' + s['duplicate_of'])
    auto = [x for x in ov[s['study_id']]]
    if auto: s['overlap_note'] = '; '.join([t for t in [s['overlap_note'], 'possible overlap (same state, place or first author, overlapping years, shared pathogen): ' + ', '.join(auto)] if t])


def wcsv(path, rows):
    with open(path, 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


wcsv(f'{OUT}/diarrhoea_studies_{VER}.csv', studies)
wcsv(f'{OUT}/diarrhoea_results_{VER}.csv', results)
wcsv(f'{OUT}/diarrhoea_screening_log_{VER}.csv', log)
pat_studies = Counter()
for sid in paths:
    for p in paths[sid]: pat_studies[p] += 1
summ = dict(records=len(recs), studies=len(studies), papers=len(set(s['pmid'] for s in studies)), result_rows=len(results),
            to_confirm=sum(1 for s in studies if 'inclusion_to_confirm' in s['flags']), duplicates=sum(1 for s in studies if s['duplicate_of']), overlap_flagged=sum(1 for s in studies if s['overlap_note']),
            states=len(set(s['state'] for s in studies if s['state'] and s['state'] != 'multiple')), no_state=sum(1 for s in studies if not s['state']),
            decisions=Counter(l['decision'] for l in log).most_common(), reasons=Counter(l['reason'] for l in log if l['decision'] == 'set aside').most_common(),
            pathogen_studies=pat_studies.most_common(), age=Counter(s['age_group'] for s in studies).most_common(), care=Counter(s['care'] for s in studies).most_common(),
            flags=Counter(f for s in studies for f in s['flags'].split('; ') if f).most_common(), unlisted=[x['note'] for x in results if x['pathogen'] == 'other_or_unlisted'][:40],
            pct_only=sum(1 for x in results if x['count_basis'] == 'percentage only'), years=[min((s['period_start'] for s in studies if s['period_start']), default=''), max((s['period_end'] for s in studies if s['period_end']), default='')],
            pub_years=[min(s['year'] for s in studies), max(s['year'] for s in studies)])
json.dump(summ, open(f'{D}/summary.json', 'w'), indent=1)
print(json.dumps(summ)[:3000])
