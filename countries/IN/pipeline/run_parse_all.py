# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
import json, os, re, sys, glob, traceback
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'pdfs')
OUT = os.path.join(HERE, 'parsed')
exec(open(os.path.join(HERE, 'parse_idsp.py')).read())


def one(fn):
    k = os.path.basename(fn)[:-4]
    y, w = k.split('_')
    try:
        rows, n = parse_pdf(fn)
        for r in rows:
            r['year'] = int(y); r['week'] = int(w); r['file'] = k + '.pdf'
        return k, rows, n, ''
    except Exception as e:
        return k, [], None, f'{type(e).__name__}: {e}'[:300]


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    files = sorted(glob.glob(f'{D}/*.pdf'))
    stats = {}
    with open(f'{OUT}/rows_raw.jsonl', 'w') as fo, ProcessPoolExecutor(max_workers=2) as ex:
        for i, (k, rows, n, err) in enumerate(ex.map(one, files, chunksize=4)):
            for r in rows: fo.write(json.dumps(r) + '\n')
            sec = {}
            for r in rows: sec[r['section']] = sec.get(r['section'], 0) + 1
            stats[k] = dict(n_stated=n, rows=len(rows), sections=sec, error=err)
            if i % 50 == 0: print(i, k, len(rows), n, err, flush=True)
    json.dump(stats, open(f'{OUT}/file_stats.json', 'w'), indent=0)
    print('files', len(files), 'rows', sum(s['rows'] for s in stats.values()), 'errors', sum(1 for s in stats.values() if s['error']))
