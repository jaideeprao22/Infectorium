# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Four-week outbreak forecast for each mapped district, from the IDSP outbreak table alone.
# Model: logistic regression on seasonal history and recent activity, fitted on earlier years,
# scored on later years (AUC, calibration), then refitted on everything and run for the weeks after the last report.
import json, math, datetime, collections, os
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')
OUT = os.path.join(ROOT, 'site', 'data', 'forecast_IND.json')
H = 4  # weeks ahead


def monday(y, w):
    try:
        return datetime.date.fromisocalendar(int(y), max(1, min(int(w), 52)), 1)
    except ValueError:
        return datetime.date.fromisocalendar(int(y), 52, 1)


def main():
    ob = json.load(open(SRC))
    rows = [r for r in ob['rows'] if r[14] and r[12] is not None]
    t0 = monday(2009, 1)
    wk = lambda r: (monday(r[7], r[8]) - t0).days // 7
    dkey = lambda r: (round(r[12], 2), round(r[13], 2))
    dist = {}
    ev = collections.defaultdict(list)  # district -> list of (week, group, disease)
    for r in rows:
        k = dkey(r)
        dist.setdefault(k, {'name': r[1], 'state': ob['states'][r[0]], 'lat': r[12], 'lon': r[13]})
        ev[k].append((wk(r), r[3], r[2]))
    T = max(w for v in ev.values() for w, _, _ in v) + 1
    keys = sorted(dist)
    K = len(keys)
    hit = np.zeros((K, T + H + 1), dtype=np.int16)
    for i, k in enumerate(keys):
        for w, _, _ in ev[k]:
            hit[i, w] += 1
    state_of = [dist[k]['state'] for k in keys]
    states = sorted(set(state_of))
    sidx = np.array([states.index(s) for s in state_of])
    shit = np.zeros((len(states), T + H + 1))
    for i in range(K):
        shit[sidx[i]] += hit[i]
    cs = np.concatenate([np.zeros((K, 1)), np.cumsum(hit, axis=1)], axis=1)  # cs[:, t] = sum of weeks < t
    scs = np.concatenate([np.zeros((len(states), 1)), np.cumsum(shit, axis=1)], axis=1)
    woy = lambda t: (t % 52)

    today = (datetime.date.today() - t0).days // 7
    GAP = int(min(26, max(0, today - T)))  # weeks between the last report and today: the reporting lag the model must bridge

    def feats(t):
        # only reports up to week c-1 are known (c = t - GAP); predict any outbreak in weeks t..t+H-1
        c = max(0, t - GAP)
        last4 = cs[:, c] - cs[:, max(0, c - 4)]
        last13 = cs[:, c] - cs[:, max(0, c - 13)]
        last52 = cs[:, c] - cs[:, max(0, c - 52)]
        seas = np.zeros(K); yrs = 0
        for back in range(52, t, 52):  # same 4-week window in every earlier year
            a = t - back
            if a < 0:
                break
            seas += (cs[:, min(a + H, c)] - cs[:, min(a, c)]) > 0
            yrs += 1
        seas = seas / yrs if yrs else seas
        st4 = (scs[:, c] - scs[:, max(0, c - 4)])[sidx]
        ever = cs[:, c] > 0
        X = np.column_stack([np.log1p(last4), np.log1p(last13), np.log1p(last52), seas, np.log1p(st4), ever, np.ones(K)])
        y = (cs[:, min(t + H, T)] - cs[:, min(t, T)]) > 0
        return X, y.astype(float)

    def fit(X, y, lam=1e-3):
        b = np.zeros(X.shape[1])
        for _ in range(30):
            p = 1 / (1 + np.exp(-X @ b))
            g = X.T @ (p - y) + lam * b
            Hm = (X * (p * (1 - p))[:, None]).T @ X + lam * np.eye(len(b))
            b -= np.linalg.solve(Hm, g)
        return b

    def auc(p, y):
        o = np.argsort(p); r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
        n1 = y.sum(); n0 = len(y) - n1
        return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else float('nan')

    first = 104  # two years of history before the first training week
    split = (monday(2022, 1) - t0).days // 7
    first = 104 + GAP
    tr = [feats(t) for t in range(first, split - H, 2)]
    te = [feats(t) for t in range(split, T - H, 2)]
    Xtr = np.vstack([a for a, _ in tr]); ytr = np.concatenate([b for _, b in tr])
    Xte = np.vstack([a for a, _ in te]); yte = np.concatenate([b for _, b in te])
    b = fit(Xtr, ytr)
    pte = 1 / (1 + np.exp(-Xte @ b))
    a_model = auc(pte, yte)
    a_seas = auc(Xte[:, 3] + 1e-6 * Xte[:, 2], yte)
    # calibration in tenths
    cal = []
    for lo in np.arange(0, 1, 0.1):
        m = (pte >= lo) & (pte < lo + 0.1)
        if m.sum() >= 50:
            cal.append([round(float(lo), 1), int(m.sum()), round(float(pte[m].mean()), 3), round(float(yte[m].mean()), 3)])
    # refit on all and forecast from the week after the last report
    al = [feats(t) for t in range(first, T - H, 2)]
    b = fit(np.vstack([a for a, _ in al]), np.concatenate([c for _, c in al]))
    Xn, _ = feats(T + GAP)
    pn = 1 / (1 + np.exp(-Xn @ b))
    start = t0 + datetime.timedelta(weeks=T + GAP)
    last_report = t0 + datetime.timedelta(weeks=T - 1)
    out = []
    for i, k in enumerate(keys):
        if pn[i] < 0.02:
            continue
        # diseases most often reported in this district in the same 4-week window of earlier years
        c = collections.Counter(d for w, _, d in ev[k] if (w - (T + GAP)) % 52 < H)
        out.append({'n': dist[k]['name'], 's': dist[k]['state'], 'lat': dist[k]['lat'], 'lon': dist[k]['lon'], 'p': round(float(pn[i]), 3),
                    'd': [ob['diseases'][d] for d, _ in c.most_common(3)]})
    out.sort(key=lambda o: -o['p'])
    res = {'from': start.isoformat(), 'to': (start + datetime.timedelta(weeks=H) - datetime.timedelta(days=1)).isoformat(), 'weeks': H, 'last_report_week': last_report.isoformat(), 'lag_weeks': GAP,
           'districts_modelled': K, 'test_period': '2022 onward', 'auc_model': round(a_model, 3), 'auc_season_only': round(a_seas, 3),
           'test_rate': round(float(yte.mean()), 3), 'calibration': cal, 'coef': [round(float(x), 3) for x in b], 'rows': out}
    json.dump(res, open(OUT, 'w'), separators=(',', ':'))
    print(f"lag {GAP} weeks; districts {K}, test AUC model {a_model:.3f} vs season-only {a_seas:.3f}, base rate {yte.mean():.3f}, forecast {start} for {H} weeks, {len(out)} districts >=2%")
    print('calibration [bin, n, predicted, observed]:', cal)


if __name__ == '__main__':
    main()
