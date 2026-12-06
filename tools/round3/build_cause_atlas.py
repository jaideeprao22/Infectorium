# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Cause atlas: for each syndrome, cause and state, the share of tested patients positive, estimated from published Indian studies
# with empirical-Bayes shrinkage. Each study is one observation; studies within a state share a state mean, and state means
# share a national mean (beta-binomial at both levels, moments estimators). States with few or small studies are pulled toward
# the national value; the 95% interval comes from the posterior beta.
import json, os, math, collections
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
EV = json.load(open(os.path.join(ROOT, 'site', 'data', 'evidence_IND.json')))
OUT = os.path.join(ROOT, 'site', 'data', 'causes_IND.json')
SKIP = {'any_pathogen', 'no_pathogen', 'mixed_infection', 'other_or_unlisted', 'contaminant', 'other_cause', 'other_virus', 'other_bacteria', 'asymptomatic_bacteriuria', 'other',
        'no_cause_found', 'coinfection', 'any_cause_identified', 'counts_pending', 'other_diagnosis', 'other_infection', 'pneumonia', 'gastroenteritis', 'urinary_tract_infection',
        'lower_respiratory_infection', 'upper_respiratory_infection', 'skin_soft_tissue_infection', 'cns_infection', 'bacteraemia', 'bacterial_sepsis', 'endocarditis', 'viral_hepatitis',
        'other_arbovirus', 'helminths', 'enteric_fever'}


def moments(ps, ns):
    """Beta prior (a, b) by weighted moments over proportions ps with sizes ns; returns (mean, a, b)."""
    w = sum(ns)
    m = sum(p * n for p, n in zip(ps, ns)) / w
    if len(ps) < 3:
        return m, None, None
    v = sum(n * (p - m) ** 2 for p, n in zip(ps, ns)) / w
    nbar = w / len(ps)
    s2 = max(v - m * (1 - m) / nbar, 1e-6)       # between-unit variance after removing binomial noise
    k = max(m * (1 - m) / s2 - 1, 0.5)          # prior strength a + b
    return m, m * k, (1 - m) * k


def main():
    out = {}
    for syn, d in EV.items():
        st = {s['id']: s for s in d['studies'] if not s.get('duplicate_of')}
        by = collections.defaultdict(list)
        for r in d['results']:
            if r[0] in st and r[1] not in SKIP and r[3] and r[2] is not None and r[3] > 0:
                by[r[1]].append((st[r[0]]['state'] or 'Unknown', float(r[2]), float(r[3])))
        res = {}
        for cause, obs in by.items():
            if len(obs) < 8:
                continue
            # study level within states: pool by state, keeping study count
            ss = collections.defaultdict(lambda: [0.0, 0.0, 0])
            for s, x, n in obs:
                if s in ('Unknown', 'Multiple', ''):
                    continue
                a = ss[s]; a[0] += x; a[1] += n; a[2] += 1
            states = {s: v for s, v in ss.items() if v[1] >= 30}
            if len(states) < 4:
                continue
            ps = [v[0] / v[1] for v in states.values()]
            # effective sizes: cap at 2000 so one giant study does not dominate the prior
            ns = [min(v[1], 2000) for v in states.values()]
            m, a0, b0 = moments(ps, ns)
            if a0 is None:
                continue
            rows = {}
            for s, (x, n, k) in states.items():
                # design effect: studies differ more than binomial, so a state's information is capped by its number of studies
                n_eff = min(n, 400 * k)
                x_eff = x / n * n_eff
                a, b = a0 + x_eff, b0 + n_eff - x_eff
                lo, hi = stats.beta.ppf([0.025, 0.975], a, b)
                rows[s] = {'est': round(a / (a + b) * 100, 1), 'lo': round(lo * 100, 1), 'hi': round(hi * 100, 1), 'raw': round(x / n * 100, 1), 'n': int(n), 'studies': k}
            lo, hi = stats.beta.ppf([0.025, 0.975], a0, b0)
            res[cause] = {'national': round(m * 100, 1), 'range_lo': round(lo * 100, 1), 'range_hi': round(hi * 100, 1), 'states': rows, 'n_states': len(rows)}
        if res:
            out[syn] = res
    json.dump(out, open(OUT, 'w'), separators=(',', ':'))
    for syn in ('fever', 'diarrhoea', 'encephalitis'):
        if syn in out:
            top = sorted(out[syn].items(), key=lambda kv: -kv[1]['national'])[:6]
            print(syn, [(c, v['national'], v['n_states']) for c, v in top])
    print('syndromes', len(out), 'cause rows', sum(len(v) for v in out.values()))
    ex = out.get('fever', {}).get('scrub_typhus', {}).get('states', {})
    print('scrub typhus by state', sorted(((s, v['est'], v['lo'], v['hi'], v['raw'], v['studies']) for s, v in ex.items()), key=lambda t: -t[1])[:8])


if __name__ == '__main__':
    main()
