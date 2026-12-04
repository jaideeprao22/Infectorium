"""India outbreak layer: find new IDSP weekly outbreak reports on the NCDC site and download them.

1. Reads https://ncdc.mohfw.gov.in/includes/WeeklyOutbreaks.php and adds report links not yet in manifest.json.
2. Downloads every report in manifest.json that is not yet in pdfs/.
Prints NEW=<number of reports downloaded> on its last line.
Part of Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
"""
import json, os, re, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PDFS = os.path.join(HERE, 'pdfs')
MAN = os.path.join(HERE, 'manifest.json')
PAGE = 'https://ncdc.mohfw.gov.in/includes/WeeklyOutbreaks.php'
UA = {'User-Agent': 'Mozilla/5.0 (Infection Atlas weekly update)'}


def get(url, timeout=90):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
        return r.read()


def main():
    os.makedirs(PDFS, exist_ok=True)
    man = json.load(open(MAN))
    have = {(m['year'], int(m['week'])) for m in man}
    added = 0
    try:
        html = get(PAGE).decode('utf8', 'ignore')
        for href, txt in re.findall(r'href="([^"]+\.pdf)"[^>]*>(.*?)</a>', html, re.I | re.S):
            y = re.search(r'/(20\d\d)/', href)
            w = re.search(r'week\s*(\d+)', re.sub(r'<[^>]+>', ' ', txt), re.I)
            if not (y and w):
                continue
            key = (int(y.group(1)), int(w.group(1)))
            if key in have:
                continue
            url = href if href.startswith('http') else 'https://ncdc.mohfw.gov.in' + ('' if href.startswith('/') else '/') + href
            man.append({'year': key[0], 'week': key[1], 'url': url})
            have.add(key)
            added += 1
    except Exception as e:
        print('could not read the NCDC page:', type(e).__name__, e)
    man.sort(key=lambda m: (m['year'], int(m['week'])))
    json.dump(man, open(MAN, 'w'), indent=0)
    new = 0
    for m in man:
        fn = os.path.join(PDFS, f"{m['year']}_{int(m['week']):02d}.pdf")
        if os.path.exists(fn):
            continue
        url = m['url'].replace('://www.idsp.mohfw.gov.in/', '://idsp.mohfw.gov.in/')
        try:
            b = get(url)
            if b[:4] == b'%PDF':
                open(fn, 'wb').write(b)
                new += 1
            else:
                print('not a PDF:', url)
        except Exception as e:
            print('failed:', url, type(e).__name__)
    print(f'links added {added}; reports in manifest {len(man)}')
    print(f'NEW={new}')


if __name__ == '__main__':
    main()
