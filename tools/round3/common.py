# Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
import json, os, time, urllib.request, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DER = os.path.join(ROOT, 'countries', 'IN', 'derived')
os.makedirs(DER, exist_ok=True)


def get(url, tries=5):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Infectorium/1.0 (https://infectorium.jaideeprao.com; open research atlas)'})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(60 * (k + 1))
            elif e.code in (400, 404):
                return None
            else:
                time.sleep(5 * (k + 1))
        except Exception:
            time.sleep(5 * (k + 1))
    return None


def cells():
    ob = json.load(open(os.path.join(ROOT, 'site', 'data', 'outbreaks_IND.json')))
    return sorted({(round(r[12]), round(r[13])) for r in ob['rows'] if r[14]})
