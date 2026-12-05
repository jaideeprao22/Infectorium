"""Build the compact JSON the website reads, from the country CSVs.
Run from the repository root: python tools/build_site_data.py
Part of Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
"""
import csv, json, os, datetime
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, 'countries', 'IN', 'data')
OUT = os.path.join(ROOT, 'site', 'data')
os.makedirs(OUT, exist_ok=True)

# Approximate centre points for drawing circles (no boundaries are drawn by this project)
CENTRE = {
 'Andaman and Nicobar Islands': [11.7, 92.7], 'Andhra Pradesh': [15.9, 79.7], 'Arunachal Pradesh': [28.2, 94.7], 'Assam': [26.2, 92.9],
 'Bihar': [25.6, 85.6], 'Chandigarh': [30.73, 76.78], 'Chhattisgarh': [21.3, 81.9], 'Dadra and Nagar Haveli and Daman and Diu': [20.4, 72.9],
 'Delhi': [28.65, 77.2], 'Goa': [15.4, 74.0], 'Gujarat': [22.6, 71.6], 'Haryana': [29.1, 76.1], 'Himachal Pradesh': [31.9, 77.2],
 'Jammu and Kashmir': [33.6, 75.0], 'Jharkhand': [23.6, 85.3], 'Karnataka': [15.0, 75.7], 'Kerala': [10.4, 76.4], 'Ladakh': [34.2, 77.6],
 'Lakshadweep': [10.6, 72.6], 'Madhya Pradesh': [23.5, 78.2], 'Maharashtra': [19.4, 75.7], 'Manipur': [24.7, 93.9], 'Meghalaya': [25.5, 91.4],
 'Mizoram': [23.2, 92.9], 'Nagaland': [26.1, 94.5], 'Odisha': [20.5, 84.4], 'Puducherry': [11.94, 79.8], 'Punjab': [30.9, 75.4],
 'Rajasthan': [26.6, 73.8], 'Sikkim': [27.5, 88.5], 'Tamil Nadu': [11.0, 78.4], 'Telangana': [17.9, 79.0], 'Tripura': [23.8, 91.7],
 'Uttar Pradesh': [26.9, 80.9], 'Uttarakhand': [30.1, 79.2], 'West Bengal': [23.0, 87.9],
}


def rows(name):
    return list(csv.DictReader(open(os.path.join(IN, name), encoding='utf8')))


def num(x):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return None


def build_outbreaks():
    ob = rows('idsp_outbreaks_v0.1.csv')
    states = sorted({r['state'] for r in ob if r['state']})
    diseases = sorted({r['disease'] for r in ob})
    groups = sorted({r['disease_group'] for r in ob})
    urls = sorted({r['report_url'] for r in ob})
    si, di, gi, ui = ({v: i for i, v in enumerate(x)} for x in (states, diseases, groups, urls))
    # District points made by tools/place_districts.py; a name with no point is drawn at its state centre (placed = 0)
    pts = {}
    pfile = os.path.join(IN, 'district_points_v0.1.csv')
    if os.path.exists(pfile):
        for p in rows('district_points_v0.1.csv'):
            if p['lat']:
                pts[(p['state'], p['district_as_written'])] = (float(p['lat']), float(p['lon']))
    data = []
    for r in ob:
        pt = pts.get((r['state'], r['district_as_written']))
        c = pt or CENTRE.get(r['state']) or [None, None]
        data.append([si.get(r['state'], -1), r['district_as_written'], di[r['disease']], gi[r['disease_group']], num(r['cases']), num(r['deaths']),
                     r['date_start'], int(r['report_year']), int(r['report_week']), r['pathogens_positive'], ui[r['report_url']], r['outbreak_id'],
                     c[0], c[1], 1 if pt else 0])
    cols = ['state', 'district', 'disease', 'group', 'cases', 'deaths', 'date_start', 'year', 'week', 'pathogens_positive', 'report', 'id', 'lat', 'lon', 'placed']
    json.dump({'country': 'IND', 'columns': cols, 'states': states, 'diseases': diseases, 'groups': groups, 'reports': urls,
               'centre': {s: CENTRE.get(s) for s in states}, 'rows': data},
              open(os.path.join(OUT, 'outbreaks_IND.json'), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
    return len(ob), (min(r['report_year'] for r in ob), max(int(r['report_year']) * 100 + int(r['report_week']) for r in ob))


def build_evidence():
    out = {}
    specs = {
        'fever': ('fever_studies_v0.2.csv', 'fever_results_v0.2.csv', 'cause', 'n_enrolled', 'city'),
        'diarrhoea': ('diarrhoea_studies_v0.1.csv', 'diarrhoea_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'hepatitis': ('hepatitis_studies_v0.1.csv', 'hepatitis_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'vector': ('vectorborne_studies_v0.1.csv', 'vectorborne_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'encephalitis': ('encephalitis_studies_v0.1.csv', 'encephalitis_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'zoonotic': ('zoonotic_studies_v0.1.csv', 'zoonotic_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'vaccinepreventable': ('vaccinepreventable_studies_v0.1.csv', 'vaccinepreventable_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'respiratory': ('respiratory_studies_v0.1.csv', 'respiratory_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'entericfever': ('entericfever_studies_v0.1.csv', 'entericfever_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'tuberculosis': ('tuberculosis_studies_v0.1.csv', 'tuberculosis_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'sepsis': ('sepsis_studies_v0.1.csv', 'sepsis_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'urinary': ('urinary_studies_v0.1.csv', 'urinary_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'sti': ('sti_studies_v0.1.csv', 'sti_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'parasitic': ('parasitic_studies_v0.1.csv', 'parasitic_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
        'fungal': ('fungal_studies_v0.1.csv', 'fungal_results_v0.1.csv', 'pathogen', 'n_tested', 'place'),
    }
    for key, (sf, rf, pcol, ncol, placecol) in specs.items():
        if not os.path.exists(os.path.join(IN, sf)):
            continue
        st = rows(sf)
        studies = {}
        for s in st:
            studies[s['study_id']] = {'id': s['study_id'], 'author': s['first_author'], 'year': s['year'], 'doi': s['doi'], 'pmid': s['pmid'],
                                      'state': s['state'], 'place': s.get(placecol, ''), 'period': '-'.join(x for x in [s['period_start'][:4], s['period_end'][:4]] if x),
                                      'n': s.get(ncol, ''), 'age': s.get('age_group', ''), 'flags': s.get('flags', ''),
                                      'duplicate_of': s.get('duplicate_of', ''), 'to_confirm': 'inclusion_to_confirm' in s.get('flags', '')}
        res = []
        for r in rows(rf):
            if r['study_id'] not in studies:
                continue
            res.append([r['study_id'], r[pcol], num(r['n_positive']), num(r['n_tested']), float(r['pct']) if r['pct'] else None, r['count_basis'], r.get('note', ''), r.get('pathogen_group', '')])
        out[key] = {'studies': list(studies.values()), 'results': res}
    json.dump(out, open(os.path.join(OUT, 'evidence_IND.json'), 'w', encoding='utf8'), separators=(',', ':'), ensure_ascii=False)
    return {k: len(v['studies']) for k, v in out.items()}


if __name__ == '__main__':
    n_ob, span = build_outbreaks()
    ev = build_evidence()
    meta = {'built': datetime.date.today().isoformat(), 'countries': {'IND': {'name': 'India', 'outbreaks': n_ob,
            'first_year': int(span[0]), 'last_report': f'{span[1] // 100} week {span[1] % 100}', 'evidence_studies': ev}}}
    json.dump(meta, open(os.path.join(OUT, 'meta.json'), 'w'), indent=1)
    print(json.dumps(meta))
