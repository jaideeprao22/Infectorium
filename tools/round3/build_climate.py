# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Climate dose-response and 2050 projection.
# Panel: every mapped district, every week from 2012. Outcome: an IDSP outbreak (by date of first case) of a disease group
# starting that week. Weather: the district's 1-degree ERA5 cell, mean temperature and rain over the 4 weeks before (lags 1-4)
# and weeks 5-8 before, and relative humidity. Logistic model with temperature and rain in bins, state, year and season terms.
# The temperature bins give the dose-response curve. For 2050, each week's temperature is shifted by the CMIP6 change for that
# month and cell (2045-2054 against 2015-2024, MRI-AGCM3-2-S) and the model's expected outbreak-weeks are recomputed.
import json, os, csv, math, datetime, collections, glob
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OB = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
DER = os.path.join(ROOT, 'countries', 'IN', 'derived')
OUT = os.path.join(ROOT, 'site', 'data', 'climate_IND.json')
GROUPS = {'Vector-borne': ['Vector-borne'], 'Diarrhoeal and foodborne': ['Diarrhoeal and foodborne', 'Enteric fever'], 'Viral hepatitis': ['Viral hepatitis'],
          'Zoonotic': ['Zoonotic'], 'Encephalitis and meningitis': ['Encephalitis and meningitis']}
TB = [-99, 18, 22, 25, 27, 29, 31, 99]   # temperature bins, deg C (reference: 25-27)
RB = [-1, 5, 20, 50, 100, 200, 9999]     # rain over 4 weeks, mm (reference: 20-50)


def fit(X, y, lam=1.0):
    b = np.zeros(X.shape[1])
    for _ in range(30):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        g = X.T @ (p - y) + lam * b
        Hm = (X * (p * (1 - p))[:, None]).T @ X + lam * np.eye(len(b))
        step = np.linalg.solve(Hm, g); b -= step
        if np.abs(step).max() < 1e-6:
            break
    cov = np.linalg.inv(Hm)
    return b, cov


def binv(x, edges):
    for i in range(len(edges) - 1):
        if edges[i] <= x < edges[i + 1]:
            return i
    return len(edges) - 2


def main():
    files = glob.glob(os.path.join(DER, 'weather', 'cell_*.csv'))
    if not files:
        print('no weather yet'); return
    W = {}
    for f in files:
        la, lo = map(int, os.path.basename(f)[5:-4].split('_'))
        W[(la, lo)] = {(int(r['iso_year']), int(r['iso_week'])): (float(r['temp_mean']), float(r['rain_sum']), float(r['rh_mean'])) for r in csv.DictReader(open(f))}
    CL = {}
    for f in glob.glob(os.path.join(DER, 'climate', 'cell_*.json')):
        la, lo = map(int, os.path.basename(f)[5:-5].split('_'))
        j = json.load(open(f)).get('MRI_AGCM3_2_S')
        if j:
            CL[(la, lo)] = {int(m): j['2050'][m][0] - j['base'][m][0] for m in j['base'] if m in j['2050']}
    D, S, G = OB['diseases'], OB['states'], OB['groups']
    dist = {}
    for r in OB['rows']:
        if r[14]:
            dist.setdefault((round(r[12], 2), round(r[13], 2)), (r[1], S[r[0]], r[12], r[13]))
    keys = [k for k, v in dist.items() if (round(v[2]), round(v[3])) in W]
    covered = len(keys) / max(1, len(dist))
    weeks = sorted({w for c in W.values() for w in c})
    weeks = [w for w in weeks if w[0] >= 2012]
    widx = {w: i for i, w in enumerate(weeks)}
    states = sorted({dist[k][1] for k in keys}); sidx = {s: i for i, s in enumerate(states)}
    years = sorted({w[0] for w in weeks}); yidx = {y: i for i, y in enumerate(years)}
    out = {'coverage': round(covered * 100, 1), 'groups': {}, 'temp_bins': TB, 'rain_bins': RB}
    cell_change = collections.defaultdict(list)
    for gname, gl in GROUPS.items():
        gi = {G.index(x) for x in gl if x in G}
        onset = collections.defaultdict(set)
        for r in OB['rows']:
            if r[3] in gi and r[14] and r[6]:
                try:
                    d0 = datetime.date.fromisoformat(r[6])
                except Exception:
                    continue
                y, w, _ = d0.isocalendar()
                onset[(round(r[12], 2), round(r[13], 2))].add((y, w))
        last_known = max((w for s in onset.values() for w in s), default=(2026, 1))
        Xr, Y, meta = [], [], []
        for k in keys:
            c = W[(round(dist[k][2]), round(dist[k][3]))]
            for i in range(8, len(weeks)):
                w = weeks[i]
                if w > (last_known[0], max(1, last_known[1] - 12)):
                    break
                past = [c.get(weeks[i - j]) for j in range(1, 9)]
                if any(p is None for p in past):
                    continue
                t4 = sum(p[0] for p in past[:4]) / 4; r4 = sum(p[1] for p in past[:4]); r8 = sum(p[1] for p in past[4:]); h4 = sum(p[2] for p in past[:4]) / 4
                Xr.append((t4, r4, r8, h4, sidx[dist[k][1]], yidx[w[0]], w[1])); Y.append(1.0 if w in onset.get(k, ()) else 0.0); meta.append((k, w))
        if sum(Y) < 100:
            continue
        Xr = np.array(Xr); Y = np.array(Y)

        def design(Xr):
            n = len(Xr); cols = [np.ones(n)]
            tb = np.array([binv(t, TB) for t in Xr[:, 0]]); rb = np.array([binv(r, RB) for r in Xr[:, 1]]); rb8 = np.array([binv(r, RB) for r in Xr[:, 2]])
            for i in range(len(TB) - 1):
                if i != 3: cols.append((tb == i).astype(float))
            for i in range(len(RB) - 1):
                if i != 2: cols.append((rb == i).astype(float))
            for i in range(len(RB) - 1):
                if i != 2: cols.append((rb8 == i).astype(float))
            cols.append((Xr[:, 3] - 70) / 10)
            for i in range(1, len(states)): cols.append((Xr[:, 4] == i).astype(float))
            for i in range(1, len(years)): cols.append((Xr[:, 5] == i).astype(float))
            a = 2 * np.pi * Xr[:, 6] / 52
            cols += [np.sin(a), np.cos(a), np.sin(2 * a), np.cos(2 * a)]
            return np.column_stack(cols)
        X = design(Xr)
        b, cov = fit(X, Y)
        se = np.sqrt(np.diag(cov))
        names = [f'{TB[i]}-{TB[i + 1]}' for i in range(len(TB) - 1)]
        curve = []
        j = 1
        for i in range(len(TB) - 1):
            if i == 3:
                curve.append({'bin': '25-27', 'or': 1.0, 'lo': 1.0, 'hi': 1.0}); continue
            curve.append({'bin': names[i].replace('-99-', '<').replace('-99', '+').replace('31-99', '31+'), 'or': round(float(np.exp(b[j])), 2), 'lo': round(float(np.exp(b[j] - 1.96 * se[j])), 2), 'hi': round(float(np.exp(b[j] + 1.96 * se[j])), 2)}); j += 1
        rain = []
        for i in range(len(RB) - 1):
            if i == 2:
                rain.append({'bin': '20-50', 'or': 1.0, 'lo': 1.0, 'hi': 1.0}); continue
            rain.append({'bin': f'{max(0, RB[i])}-{RB[i + 1]}' if RB[i + 1] < 9999 else f'{RB[i]}+', 'or': round(float(np.exp(b[j])), 2), 'lo': round(float(np.exp(b[j] - 1.96 * se[j])), 2), 'hi': round(float(np.exp(b[j] + 1.96 * se[j])), 2)}); j += 1
        # 2050: shift temperatures by the CMIP6 monthly change for the cell (2-degree climate cell holding the 1-degree weather cell)
        delta = np.zeros(len(Xr)); ok = np.zeros(len(Xr), bool)
        for n_, (k, w) in enumerate(meta):
            la, lo = round(dist[k][2]), round(dist[k][3]); cc = CL.get((2 * round(la / 2), 2 * round(lo / 2)))
            if cc:
                mon = datetime.date.fromisocalendar(w[0], min(w[1], 52), 1).month
                delta[n_] = cc.get(mon, 0); ok[n_] = True
        proj = None
        if ok.mean() > 0.5:
            X2 = Xr.copy(); X2[:, 0] = X2[:, 0] + delta
            p1 = 1 / (1 + np.exp(-design(Xr[ok]) @ b)); p2 = 1 / (1 + np.exp(-design(X2[ok]) @ b))
            proj = round(float((p2.sum() / p1.sum() - 1) * 100), 1)
            per = collections.defaultdict(lambda: [0.0, 0.0])
            for (k, w), a1, a2 in zip([m for m, o in zip(meta, ok) if o], p1, p2):
                c = (round(dist[k][2]), round(dist[k][3])); per[c][0] += a1; per[c][1] += a2
            for c, (a1, a2) in per.items():
                cell_change[c].append((gname, (a2 / a1 - 1) * 100 if a1 > 0 else 0))
        out['groups'][gname] = {'events': int(Y.sum()), 'weeks': len(Y), 'temp_or': curve, 'rain4_or': rain, 'change_2050_pct': proj,
                                'mean_warming': round(float(delta[ok].mean()), 2) if ok.any() else None}
        print(gname, int(Y.sum()), [c['or'] for c in curve], 'rain', [r['or'] for r in rain], '2050', proj)
    cells = [{'lat': c[0], 'lon': c[1], 'change': round(sum(v for g, v in lst if g == 'Vector-borne') or 0, 1)} for c, lst in cell_change.items()]
    out['cells'] = cells
    rows = ''.join(f"<tr><td>{g}</td>{''.join(f'<td>{c["or"]}</td>' for c in v['temp_or'])}<td><b>{'' if v['change_2050_pct'] is None else ('+' if v['change_2050_pct'] >= 0 else '') + str(v['change_2050_pct']) + '%'}</b></td></tr>" for g, v in out['groups'].items())
    head = ''.join(f'<th>{c["bin"]}°C</th>' for c in next(iter(out['groups'].values()))['temp_or']) if out['groups'] else ''
    out['html'] = (f"<h4>Outbreak odds by temperature of the previous 4 weeks (reference 25–27 °C)</h4><table class=\"pTab\"><tr><th>Group</th>{head}<th>2050</th></tr>{rows}</table>"
                   f"<p class=\"gSmall\">Logistic model on {sum(v['weeks'] for v in out['groups'].values()):,} district-weeks since 2012 ({out['coverage']}% of mapped districts with weather so far), with rain, humidity, state, year and season terms. "
                   f"2050: weekly temperatures shifted by the CMIP6 MRI-AGCM3-2-S change from 2015–2024 to 2045–2054, holding everything else fixed. Map: change in expected vector-borne outbreak-weeks, red up, blue down. One climate model; treat as a direction, not a forecast.</p>")
    json.dump(out, open(OUT, 'w'), separators=(',', ':'))


if __name__ == '__main__':
    main()
