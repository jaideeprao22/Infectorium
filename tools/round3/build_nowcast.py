# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Early warning from Wikipedia page views.
# For each disease and each Indian-language Wikipedia, weekly page views are turned into an anomaly (log views against the
# same reader's previous 52 weeks). The outcome is an IDSP outbreak of that disease starting (date of first case) in the
# language's states within the next 4 weeks. A logistic model with season terms alone is compared with season + page-view
# anomaly, trained on earlier years and scored on each later year in turn (rolling origin). IDSP publishes about 10 weeks
# after onset, so a signal that predicts onsets gives that much warning before the official report.
import json, os, math, datetime, collections
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OB = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
WIKI = os.path.join(ROOT, 'countries', 'IN', 'derived', 'wiki_pageviews.json')
OUT = os.path.join(ROOT, 'site', 'data', 'nowcast_IND.json')
LANG_STATES = {'hi': ['Uttar Pradesh', 'Bihar', 'Madhya Pradesh', 'Rajasthan', 'Haryana', 'Delhi', 'Jharkhand', 'Chhattisgarh', 'Uttarakhand', 'Himachal Pradesh'],
               'te': ['Telangana', 'Andhra Pradesh'], 'ta': ['Tamil Nadu', 'Puducherry'], 'ml': ['Kerala'], 'kn': ['Karnataka'], 'mr': ['Maharashtra'],
               'bn': ['West Bengal', 'Tripura'], 'gu': ['Gujarat'], 'or': ['Odisha'], 'pa': ['Punjab'], 'as': ['Assam']}
LANG_NAME = {'hi': 'Hindi', 'te': 'Telugu', 'ta': 'Tamil', 'ml': 'Malayalam', 'kn': 'Kannada', 'mr': 'Marathi', 'bn': 'Bengali', 'gu': 'Gujarati', 'or': 'Odia', 'pa': 'Punjabi', 'as': 'Assamese'}
DIS = {'dengue': ['Dengue'], 'malaria': ['Malaria'], 'chikungunya': ['Chikungunya'], 'scrub_typhus': ['Scrub typhus'], 'leptospirosis': ['Leptospirosis'], 'cholera': ['Cholera'],
       'hepatitis_a': ['Hepatitis A', 'Viral hepatitis'], 'typhoid': ['Typhoid or enteric fever'], 'japanese_encephalitis': ['Japanese encephalitis', 'Acute encephalitis syndrome'],
       'measles': ['Measles'], 'mumps': ['Mumps']}
H = 4


def week_of(d):
    y, w, _ = d.isocalendar()
    return y * 100 + w


def fit(X, y, lam=1e-2):
    b = np.zeros(X.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-np.clip(X @ b, -30, 30)))
        g = X.T @ (p - y) + lam * b
        Hm = (X * (p * (1 - p))[:, None]).T @ X + lam * np.eye(len(b))
        b -= np.linalg.solve(Hm, g)
    return b


def auc(p, y):
    o = np.argsort(p); r = np.empty(len(p)); r[o] = np.arange(1, len(p) + 1)
    n1 = y.sum(); n0 = len(y) - n1
    return float((r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else float('nan')


def main():
    if not os.path.exists(WIKI):
        print('no page-view data yet'); return
    W = json.load(open(WIKI))
    D, S = OB['diseases'], OB['states']
    onsets = collections.defaultdict(set)  # (disease key, lang) -> set of onset weeks
    for r in OB['rows']:
        try:
            d0 = datetime.date.fromisoformat(r[6])
        except Exception:
            continue
        for k, names in DIS.items():
            if D[r[2]] in names:
                for lg, sts in LANG_STATES.items():
                    if S[r[0]] in sts:
                        onsets[(k, lg)].add(week_of(d0))
    def dd(x):
        try:
            return datetime.date.fromisoformat(x)
        except Exception:
            return None
    last_onset = max(d for d in (dd(r[6]) for r in OB['rows']) if d and d <= datetime.date.today())
    rows, current = [], []
    for key, ser in W['series'].items():
        k, lg = key.split('|')
        if lg not in LANG_STATES or k not in DIS:
            continue
        wk = collections.defaultdict(int)
        for day, v in ser['v'].items():
            wk[week_of(datetime.date(int(day[:4]), int(day[4:6]), int(day[6:])))] += v
        weeks = sorted(wk)
        if len(weeks) < 150 or sum(wk.values()) < 2000:
            continue
        lv = np.log1p(np.array([wk[w] for w in weeks], float))
        on = onsets.get((k, lg), set())
        for i in range(52, len(weeks)):
            base = lv[i - 52:i]
            z = (lv[i] - np.median(base)) / (np.std(base) + 0.05)
            z1 = (lv[i - 1] - np.median(lv[i - 53:i - 1])) / (np.std(lv[i - 53:i - 1]) + 0.05) if i > 52 else z
            w = weeks[i]; y, ww = divmod(w, 100)
            mon = datetime.date.fromisocalendar(y, min(ww, 52), 1)
            future = [week_of(mon + datetime.timedelta(weeks=j)) for j in range(1, H + 1)]
            known = mon + datetime.timedelta(weeks=H) <= last_onset - datetime.timedelta(weeks=12)  # outcome window fully reported
            hist = sum(1 for x in on if x // 100 < y and abs((x % 100) - ww) <= 4) / max(1, y - 2015)  # same weeks in earlier years
            row = {'k': k, 'lg': lg, 'y': y, 'w': ww, 'z': float(z), 'z1': float(z1), 'hist': hist, 'out': int(any(f in on for f in future)), 'known': known}
            (rows if known else current).append(row)
    if not rows:
        print('no rows'); return

    def X_of(rs, with_pv):
        cols = []
        for r in rs:
            a = 2 * math.pi * r['w'] / 52
            v = [1.0, math.sin(a), math.cos(a), math.sin(2 * a), math.cos(2 * a), math.log1p(r['hist'] * 10)]
            v += [r['k'] == d for d in list(DIS)[1:]] + [r['lg'] == lg for lg in list(LANG_STATES)[1:]]
            if with_pv:
                v += [r['z'], r['z1'], max(r['z'], 0) ** 2]
            cols.append(v)
        return np.array(cols, float)
    years = sorted({r['y'] for r in rows})
    res_y, P0, P1, Y = [], [], [], []
    for ty in [y for y in years if y >= 2019]:
        tr = [r for r in rows if r['y'] < ty]; te = [r for r in rows if r['y'] == ty]
        if not te or sum(r['out'] for r in te) < 5:
            continue
        y_tr = np.array([r['out'] for r in tr], float); y_te = np.array([r['out'] for r in te], float)
        b0 = fit(X_of(tr, False), y_tr); b1 = fit(X_of(tr, True), y_tr)
        p0 = 1 / (1 + np.exp(-X_of(te, False) @ b0)); p1 = 1 / (1 + np.exp(-X_of(te, True) @ b1))
        res_y.append({'year': ty, 'auc_season': round(auc(p0, y_te), 3), 'auc_pageviews': round(auc(p1, y_te), 3), 'n': len(te), 'events': int(y_te.sum())})
        P0 += list(p0); P1 += list(p1); Y += list(y_te)
    P0, P1, Y = map(np.array, (P0, P1, Y))
    a0, a1 = auc(P0, Y), auc(P1, Y)
    # which disease-language pairs carry the signal
    by = collections.defaultdict(lambda: [[], [], []])
    for r, p0, p1 in zip([r for r in rows if r['y'] >= 2019 and r['y'] in {x['year'] for x in res_y}], P0, P1):
        t = by[(r['k'], r['lg'])]; t[0].append(p0); t[1].append(p1); t[2].append(r['out'])
    pairs = []
    for (k, lg), (p0, p1, yy) in by.items():
        yy = np.array(yy, float)
        if yy.sum() >= 8 and len(yy) - yy.sum() >= 8:
            pairs.append({'disease': k, 'lang': lg, 'auc_season': round(auc(np.array(p0), yy), 3), 'auc_pageviews': round(auc(np.array(p1), yy), 3), 'events': int(yy.sum())})
    pairs.sort(key=lambda x: -(x['auc_pageviews'] - x['auc_season']))
    # current nowcast: refit on all known rows, score the latest week of each series
    yA = np.array([r['out'] for r in rows], float); b1 = fit(X_of(rows, True), yA)
    latest = {}
    for r in current:
        key = (r['k'], r['lg'])
        if key not in latest or (r['y'], r['w']) > (latest[key]['y'], latest[key]['w']):
            latest[key] = r
    now = []
    for r in latest.values():
        p = float(1 / (1 + np.exp(-X_of([r], True) @ b1))[0])
        now.append({'disease': r['k'], 'lang': r['lg'], 'region': LANG_NAME[r['lg']] + '-speaking states', 'states': LANG_STATES[r['lg']], 'week': f"{r['y']} week {r['w']}", 'z': round(r['z'], 2), 'p': round(p, 3)})
    now.sort(key=lambda x: -x['p'])
    gain = a1 - a0
    verdict = ('Page views add a clear early signal' if gain >= 0.03 else 'Page views add a small signal' if gain >= 0.01 else 'Page views add no useful signal beyond the season')
    pair_li = ''.join('<li>{} , {}: AUC {} against {} <span class="gSrc">{} outbreaks</span></li>'.format(p['disease'].replace('_', ' '), LANG_NAME[p['lang']], p['auc_pageviews'], p['auc_season'], p['events']) for p in pairs[:6]).replace(' , ', ', ')
    now_li = ''.join('<li>{}, {}: <b>{}%</b> <span class="gSrc">page views {:+.1f} SD, {}</span></li>'.format(n['disease'].replace('_', ' '), n['region'], round(n['p'] * 100), n['z'], n['week']) for n in now[:8])
    html = ('<span class="gTag" style="background:#38bdf8;color:#111">Early warning</span><h3>' + verdict + '</h3>'
            '<p>Tested on ' + ', '.join(str(x['year']) for x in res_y) + f' after training on earlier years: AUC <b>{a1:.3f}</b> with page views against <b>{a0:.3f}</b> with season and past years alone, '
            'for predicting an IDSP outbreak that starts in the next 4 weeks in the states that read each language.</p>'
            '<p>IDSP publishes about 10 weeks after the first case, so a page-view signal that predicts onsets warns roughly 10 weeks before the official report.</p>'
            '<h4>Strongest signals (disease, language)</h4><ol class="gBrief">' + pair_li + '</ol>'
            "<h4>This week's highest chances</h4><ol class=\"gBrief\">" + now_li + '</ol>'
            '<p class="gSmall">Wikipedia page views (Wikimedia API, user traffic) for 11 diseases in 11 Indian-language Wikipedias, weekly since July 2015. '
            'A language stands for the states where it is the main language, so the signal is regional, not district-level. Refreshed by the research job.</p>')
    json.dump({'auc_season': round(a0, 3), 'auc_pageviews': round(a1, 3), 'by_year': res_y, 'pairs': pairs[:20], 'now': now[:30], 'html': html}, open(OUT, 'w'), separators=(',', ':'))
    print(f'AUC season {a0:.3f} pageviews {a1:.3f}; years {res_y}; top pairs {pairs[:4]}')


if __name__ == '__main__':
    main()
