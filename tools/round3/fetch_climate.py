# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# CMIP6 daily temperature and rain (Open-Meteo climate API, MRI_AGCM3_2_S, about 20 km), on a 2-degree grid, for 2015-2024 and 2045-2054,
# summarised as monthly means per 1-degree cell: the change from the 2015-2024 model climate to 2045-2054.
import os, json, collections
from common import get, cells, DER


def cells2():
    return sorted({(2 * round(la / 2), 2 * round(lo / 2)) for la, lo in cells()})

MAX = int(os.environ.get('MAX_CELLS', '40'))
MODELS = ['MRI_AGCM3_2_S']
OUT = os.path.join(DER, 'climate'); os.makedirs(OUT, exist_ok=True)
done = 0
for la, lo in cells2():
    f = os.path.join(OUT, f'cell_{la}_{lo}.json')
    if os.path.exists(f):
        continue
    res = {}
    for m in MODELS:
        per = {}
        for tag, a, b in (('base', '2015-01-01', '2024-12-31'), ('2050', '2045-01-01', '2054-12-31')):
            j = get(f'https://climate-api.open-meteo.com/v1/climate?latitude={la}&longitude={lo}&start_date={a}&end_date={b}&models={m}&daily=temperature_2m_mean,precipitation_sum')
            if not j or 'daily' not in j:
                per = None; break
            d = j['daily']; mon = collections.defaultdict(lambda: [0, 0.0, 0.0])
            for t, T, P in zip(d['time'], d['temperature_2m_mean'], d['precipitation_sum']):
                if T is None:
                    continue
                x = mon[int(t[5:7])]; x[0] += 1; x[1] += T; x[2] += P or 0
            per[tag] = {k: [round(v[1] / v[0], 2), round(v[2] / 10, 1)] for k, v in mon.items()}  # mean temp, mean monthly rain over 10 years
        if per:
            res[m] = per
    if res:
        json.dump(res, open(f, 'w'))
        done += 1
    if done >= MAX:
        break
left = sum(1 for la, lo in cells2() if not os.path.exists(os.path.join(OUT, f'cell_{la}_{lo}.json')))
print(f'fetched {done}; cells left {left}')
