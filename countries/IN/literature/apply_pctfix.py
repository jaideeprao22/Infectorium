# Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
import csv, json, re, sys
from collections import OrderedDict, Counter

R = '/home/claude/results'
D = '/home/claude/fever/diarr'
rows = list(csv.DictReader(open(f'{R}/diarrhoea_results_v0.1.csv')))
studies = list(csv.DictReader(open(f'{R}/diarrhoea_studies_v0.1.csv')))
rowmap = json.load(open(f'{D}/pctcheck_rowmap.json'))
ans = {a['id']: a for a in csv.DictReader(open(f'{D}/pctcheck_answers.csv'))}
PG = {}
exec(re.search(r'^GROUPS = .*?^}', open(f'{D}/build_diarr.py').read(), re.S | re.M).group(0))
for g, ps in GROUPS.items():
    for p in ps: PG[p] = g

checked = set(k.split(':')[0] for k in rowmap)
for r in rows:
    r['checked'] = 'second reading' if r['study_id'] in checked else ''
drop, log, notes = set(), Counter(), {}
for sid, a in ans.items():
    if a.get('ok') != 'N' or not a.get('fix'): continue
    for ent in re.split(r';\s*', a['fix']):
        m = re.match(r'\s*R(\d+)\s*=\s*(.+)$', ent)
        if not m: log['unparsed'] += 1; continue
        key = f'{sid}:R{m.group(1)}'
        if key not in rowmap: log['unknown row'] += 1; continue
        i = rowmap[key]; r = rows[i]; v = m.group(2).strip()
        if v.lower().startswith('drop'):
            drop.add(i); log['dropped'] += 1
            notes.setdefault(sid, []).append(f"{r['pathogen']} result removed on second reading{(' ' + v[4:].strip()) if v[4:].strip() else ''}")
            continue
        if v.lower().startswith('rename:'):
            new = v.split(':', 1)[1].strip().lower()
            r['note'] = '; '.join(x for x in [r['note'], f"renamed from {r['pathogen']} on second reading"] if x)
            r['pathogen'] = new; r['pathogen_group'] = PG.get(new, 'other'); log['renamed'] += 1; continue
        m2 = re.match(r'([\d.]+)\s*%\s*/\s*([\d,]+)', v)
        if m2:
            p, n = float(m2.group(1)), int(m2.group(2).replace(',', ''))
            if n == 0 or p > 100: log['bad value'] += 1; continue
            x = p / 100 * n; k = int(round(x))
            r.update(n_positive=k, n_tested=n, pct=p, count_basis='derived from reported %' if abs(x - k) <= 0.3 else 'approximate: derived from a rounded %')
            log['resized'] += 1; continue
        m3 = re.match(r'([\d,]+)\s*/\s*([\d,]+)', v)
        if m3:
            k, n = int(m3.group(1).replace(',', '')), int(m3.group(2).replace(',', ''))
            if n == 0 or k > n: log['bad value'] += 1; continue
            r.update(n_positive=k, n_tested=n, pct=round(100 * k / n, 1), count_basis='reported count'); log['recounted'] += 1; continue
        log['unparsed'] += 1
rows = [r for i, r in enumerate(rows) if i not in drop]
for s in studies:
    if s['study_id'] in notes:
        s['screening_note'] = '; '.join(x for x in [s['screening_note']] + notes[s['study_id']] if x)
for path, data in ((f'{R}/diarrhoea_results_v0.1.csv', rows), (f'{R}/diarrhoea_studies_v0.1.csv', studies)):
    with open(path, 'w', newline='') as fo:
        w = csv.DictWriter(fo, fieldnames=list(data[0])); w.writeheader(); w.writerows(data)
s = json.load(open(f'{D}/summary.json'))
s['result_rows'] = len(rows); s['pctcheck'] = dict(log); s['pctcheck_studies'] = len(checked)
s['pctcheck_changed_studies'] = sum(1 for a in ans.values() if a.get('ok') == 'N')
s['pct_only'] = sum(1 for r in rows if r['count_basis'] == 'percentage only')
pc = Counter(); seen = set()
for r in rows:
    if (r['study_id'], r['pathogen']) not in seen: seen.add((r['study_id'], r['pathogen'])); pc[r['pathogen']] += 1
s['pathogen_studies'] = pc.most_common()
json.dump(s, open(f'{D}/summary.json', 'w'), indent=1)
print(dict(log), 'rows now', len(rows), 'studies changed', s['pctcheck_changed_studies'])
