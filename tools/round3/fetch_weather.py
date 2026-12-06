# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
# Weekly weather 2012 onward for every 1-degree cell holding a mapped district (ERA5 through the Open-Meteo archive API).
# Resumable: each run fetches up to MAX cells, so the free daily limit is respected.
import os, sys, csv, datetime, collections
from common import get, cells, DER

MAX = int(os.environ.get('MAX_CELLS', '55'))
OUT = os.path.join(DER, 'weather'); os.makedirs(OUT, exist_ok=True)
end = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
done = 0
for la, lo in cells():
    f = os.path.join(OUT, f'cell_{la}_{lo}.csv')
    if os.path.exists(f):
        continue
    j = get(f'https://archive-api.open-meteo.com/v1/archive?latitude={la}&longitude={lo}&start_date=2012-01-01&end_date={end}&daily=temperature_2m_mean,precipitation_sum,relative_humidity_2m_mean&timezone=Asia%2FKolkata')
    if not j or 'daily' not in j:
        print('failed', la, lo); continue
    d = j['daily']; wk = collections.defaultdict(lambda: [0, 0.0, 0.0, 0.0])
    for t, T, P, H in zip(d['time'], d['temperature_2m_mean'], d['precipitation_sum'], d['relative_humidity_2m_mean']):
        if T is None:
            continue
        y, w, _ = datetime.date.fromisoformat(t).isocalendar()
        a = wk[(y, w)]; a[0] += 1; a[1] += T; a[2] += P or 0; a[3] += H or 0
    with open(f, 'w', newline='') as fh:
        cw = csv.writer(fh); cw.writerow(['iso_year', 'iso_week', 'temp_mean', 'rain_sum', 'rh_mean'])
        for (y, w), a in sorted(wk.items()):
            cw.writerow([y, w, round(a[1] / a[0], 2), round(a[2], 1), round(a[3] / a[0], 1)])
    done += 1
    if done >= MAX:
        break
left = sum(1 for la, lo in cells() if not os.path.exists(os.path.join(OUT, f'cell_{la}_{lo}.csv')))
print(f'fetched {done}; cells left {left}')
