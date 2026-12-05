# Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
import json, re, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
from collections import Counter, defaultdict

exec(open(os.path.join(HERE, 'parse_idsp.py')).read())
B = HERE
OUTD = os.path.join(HERE, '..', 'data')
VER = 'v0.1'

rows = [json.loads(l) for l in open(f'{B}/parsed/rows_raw.jsonl')]
stats = json.load(open(f'{B}/parsed/file_stats.json'))
manifest = json.load(open(f'{B}/manifest.json'))
url_of = {f"{m['year']}_{int(m['week']):02d}": m['url'] for m in manifest}

GROUP = {
 'Acute diarrhoeal disease': 'Diarrhoeal and foodborne', 'Food poisoning': 'Diarrhoeal and foodborne', 'Acute gastroenteritis': 'Diarrhoeal and foodborne',
 'Cholera': 'Diarrhoeal and foodborne', 'Shigellosis': 'Diarrhoeal and foodborne', 'Dysentery': 'Diarrhoeal and foodborne', 'Amoebiasis': 'Diarrhoeal and foodborne',
 'Typhoid or enteric fever': 'Enteric fever', 'Hepatitis A': 'Viral hepatitis', 'Hepatitis E': 'Viral hepatitis', 'Viral hepatitis': 'Viral hepatitis',
 'Chickenpox': 'Vaccine-preventable and rash', 'Measles': 'Vaccine-preventable and rash', 'Rubella': 'Vaccine-preventable and rash', 'Mumps': 'Vaccine-preventable and rash',
 'Diphtheria': 'Vaccine-preventable and rash', 'Pertussis': 'Vaccine-preventable and rash', 'Tetanus': 'Vaccine-preventable and rash', 'Acute flaccid paralysis or polio': 'Vaccine-preventable and rash',
 'Hand, foot and mouth disease': 'Vaccine-preventable and rash',
 'Dengue': 'Vector-borne', 'Chikungunya': 'Vector-borne', 'Zika': 'Vector-borne', 'Malaria': 'Vector-borne', 'Japanese encephalitis': 'Vector-borne',
 'Acute encephalitis syndrome': 'Encephalitis and meningitis', 'Meningitis': 'Encephalitis and meningitis', 'Kala-azar': 'Vector-borne',
 'Leptospirosis': 'Zoonotic', 'Scrub typhus': 'Zoonotic', 'Rickettsial infection': 'Zoonotic', 'Kyasanur forest disease': 'Zoonotic', 'Crimean-Congo haemorrhagic fever': 'Zoonotic',
 'Nipah virus disease': 'Zoonotic', 'Anthrax': 'Zoonotic', 'Brucellosis': 'Zoonotic', 'Plague': 'Zoonotic', 'Rabies or animal bite': 'Zoonotic', 'Mpox': 'Zoonotic',
 'Influenza': 'Respiratory', 'Influenza-like illness': 'Respiratory', 'COVID-19': 'Respiratory', 'Acute respiratory infection or pneumonia': 'Respiratory',
 'Conjunctivitis': 'Other infections', 'Scabies': 'Other infections', 'Fever, cause unspecified': 'Fever, cause unspecified',
 'Mushroom poisoning': 'Poisoning', 'Other poisoning': 'Poisoning', 'Other or unclassified': 'Other or unclassified',
}

PATH = [
 ('vibrio_cholerae', r'vibrio\s*cholerae|v\.\s*cholerae|\bcholera\b'), ('shigella', r'shigell'), ('salmonella_typhi', r'(?:s\.|salmonella)\s*typhi\b|\btyphi\b'),
 ('salmonella_other', r'salmonella(?!\s*typhi\b)'), ('e_coli', r'e\.\s*coli|escherichia'), ('staphylococcus_aureus', r'staph[a-z.]*\s*aureus|s\.\s*aureus'),
 ('bacillus_cereus', r'bacillus\s*cereus|b\.\s*cereus'), ('rotavirus', r'rota\s*virus'), ('norovirus', r'noro\s*virus'), ('adenovirus', r'adeno\s*virus'),
 ('hepatitis_a', r'hepatitis\s*a\b|\bhav\b|anti[-\s]*hav'), ('hepatitis_b', r'hepatitis\s*b\b|\bhbv\b|hbsag|anti[-\s]*hbc'), ('hepatitis_e', r'hepatitis\s*e\b|\bhev\b|anti[-\s]*hev'),
 ('dengue', r'dengue|\bns1\b'), ('chikungunya', r'chikun'), ('japanese_encephalitis', r'japanese\s*encephalitis|\bje\b'), ('malaria', r'malaria|falciparum|vivax|\bpf\b|\bpv\b'),
 ('leptospira', r'leptospir'), ('scrub_typhus', r'scrub\s*typhus|tsutsugamushi'), ('measles', r'measles'), ('rubella', r'rubella'), ('diphtheria', r'diphther'),
 ('influenza', r'h1n1|h3n2|influenza'), ('varicella_zoster', r'varicella|chicken\s*pox'), ('mumps', r'mumps'), ('covid19', r'covid|sars[-\s]*cov'),
 ('kfd_virus', r'kyasanur|\bkfd\b'), ('cchf_virus', r'cchf|crimean'), ('nipah_virus', r'nipah'), ('zika_virus', r'zika'), ('anthrax', r'anthrax|b\.\s*anthracis'),
 ('entamoeba', r'entamoeba|e\.\s*histolytica|amoeb'), ('giardia', r'giardia'), ('cryptosporidium', r'cryptospor'), ('klebsiella', r'klebsiella'),
 ('clostridium', r'clostridi'), ('enterovirus', r'entero\s*virus'), ('mpox', r'monkey\s*pox|mpox'),
]
POS = re.compile(r'positive|isolated|detected|confirmed|grew|growth\s+of|showed\s+presence|identified', re.I)
NEG = re.compile(r'negative|not\s+(?:isolated|detected|found)|no\s+(?:growth|pathogen)|nil\s+growth', re.I)


def pathogens(text):
    pos, men = [], []
    for sent in re.split(r'(?<=[.;])\s+', text or ''):
        s = sent.lower()
        for name, pat in PATH:
            if re.search(pat, s):
                if name not in men: men.append(name)
                if POS.search(s) and not NEG.search(s) and name not in pos: pos.append(name)
    return pos, men


def dkey(s):
    s = re.sub(r'^\s*\(?\s*(?:[ivxlcdm]{1,6}|\d{1,3})\s*[.)]\s*', '', s or '', flags=re.I)
    return re.sub(r'[^a-z]', '', s.lower())


# UID state-code to state, learned from rows that carry both
code_votes = defaultdict(Counter)
EXTRA = [('foodborne', 'Food poisoning'), ('foodpos', 'Food poisoning'), ('diarh', 'Acute diarrhoeal disease'), ('dairrh', 'Acute diarrhoeal disease'), ('diarrh', 'Acute diarrhoeal disease'),
         ('acutege', 'Acute gastroenteritis'), ('flaccid', 'Acute flaccid paralysis or polio'), ('melioid', 'Melioidosis'), ('febrileillness', 'Fever, cause unspecified'),
         ('dropsy', 'Epidemic dropsy'), ('chandipura', 'Chandipura virus disease'), ('chickun', 'Chikungunya'), ('filaria', 'Filariasis'), ('westnile', 'West Nile fever'),
         ('adeno', 'Adenovirus infection'), ('h3n2', 'Influenza'), ('enceph', 'Acute encephalitis syndrome'), ('kyas', 'Kyasanur forest disease')]
GROUP.update({'Melioidosis': 'Other infections', 'Epidemic dropsy': 'Poisoning', 'Chandipura virus disease': 'Encephalitis and meningitis', 'Filariasis': 'Vector-borne',
              'West Nile fever': 'Vector-borne', 'Adenovirus infection': 'Other infections'})
NOTE_INFER = [(r'loose\s*motion|diarr|gastro|vomit|watery\s*stool|cholera', 'Acute diarrhoeal disease'), (r'jaundice|hepatitis', 'Viral hepatitis'),
              (r'encephal|altered\s*sensorium|convuls', 'Acute encephalitis syndrome'), (r'\bfever\b', 'Fever, cause unspecified')]


def disease_of(raw, note):
    d = canon_disease(raw)
    k = re.sub(r'[^a-z0-9]', '', (raw or '').lower())
    if d == 'Other or unclassified':
        for frag, name in EXTRA:
            if frag in k: return name, 'as written'
        if k in ('acute', 'food', 'suspected', 'viral', 'suspectedfood'):
            if k.startswith('food') or 'food' in (note or '').lower()[:200] and re.search(r'consum|ate|eaten|meal|feast', (note or '').lower()):
                return 'Food poisoning', 'inferred from the note (disease cell split in the PDF)'
            for pat, name in NOTE_INFER:
                if re.search(pat, (note or '').lower()): return name, 'inferred from the note (disease cell split in the PDF)'
    return d, 'as written'


for r in rows:
    st = canon_state(r['state_raw'])
    if r['uid'] and st: code_votes[r['uid'].split('/')[0]][st] += 1
CODE = {c: v.most_common(1)[0][0] for c, v in code_votes.items() if v.most_common(1)[0][1] >= 3 and v.most_common(1)[0][1] / sum(v.values()) >= 0.8}

order = lambda r: (r['year'], r['week'], r['page'])
rows.sort(key=order)
EXTRA = [('foodborne', 'Food poisoning'), ('foodpos', 'Food poisoning'), ('diarh', 'Acute diarrhoeal disease'), ('dairrh', 'Acute diarrhoeal disease'), ('diarrh', 'Acute diarrhoeal disease'),
         ('acutege', 'Acute gastroenteritis'), ('flaccid', 'Acute flaccid paralysis or polio'), ('melioid', 'Melioidosis'), ('febrileillness', 'Fever, cause unspecified'),
         ('dropsy', 'Epidemic dropsy'), ('chandipura', 'Chandipura virus disease'), ('chickun', 'Chikungunya'), ('filaria', 'Filariasis'), ('westnile', 'West Nile fever'),
         ('adeno', 'Adenovirus infection'), ('h3n2', 'Influenza'), ('enceph', 'Acute encephalitis syndrome'), ('kyas', 'Kyasanur forest disease')]
GROUP.update({'Melioidosis': 'Other infections', 'Epidemic dropsy': 'Poisoning', 'Chandipura virus disease': 'Encephalitis and meningitis', 'Filariasis': 'Vector-borne',
              'West Nile fever': 'Vector-borne', 'Adenovirus infection': 'Other infections'})
NOTE_INFER = [(r'loose\s*motion|diarr|gastro|vomit|watery\s*stool|cholera', 'Acute diarrhoeal disease'), (r'jaundice|hepatitis', 'Viral hepatitis'),
              (r'encephal|altered\s*sensorium|convuls', 'Acute encephalitis syndrome'), (r'\bfever\b', 'Fever, cause unspecified')]


def disease_of(raw, note):
    d = canon_disease(raw)
    k = re.sub(r'[^a-z0-9]', '', (raw or '').lower())
    if d == 'Other or unclassified':
        for frag, name in EXTRA:
            if frag in k: return name, 'as written'
        if k in ('acute', 'food', 'suspected', 'viral', 'suspectedfood'):
            if k.startswith('food') or 'food' in (note or '').lower()[:200] and re.search(r'consum|ate|eaten|meal|feast', (note or '').lower()):
                return 'Food poisoning', 'inferred from the note (disease cell split in the PDF)'
            for pat, name in NOTE_INFER:
                if re.search(pat, (note or '').lower()): return name, 'inferred from the note (disease cell split in the PDF)'
    return d, 'as written'


for r in rows:
    st = canon_state(r['state_raw'])
    if not st and r['uid']: st = CODE.get(r['uid'].split('/')[0], '')
    r['state'] = st
    r['disease'], r['disease_source'] = disease_of(r['disease_raw'], r['comments'])
    r['key'] = r['uid'] if r['uid'] else '|'.join([st, dkey(r['district_raw']), r['disease'], r['date_start']])

outb = {}
dups = 0
for r in rows:
    if r['section'] not in ('this_week', 'late_report'): continue
    if r['key'] in outb: dups += 1; continue
    outb[r['key']] = dict(first=r, follow=[])
unmatched = []
for r in rows:
    if r['section'] != 'follow_up': continue
    o = outb.get(r['key'])
    if o and order(r) >= order(o['first']): o['follow'].append(r)
    else: unmatched.append(r)
fu_only = {}
for r in unmatched:
    if r['key'] in fu_only: fu_only[r['key']]['follow'].append(r)
    else: fu_only[r['key']] = dict(first=r, follow=[])

recs = []
for kind, src in (('reported', outb), ('follow_up_only', fu_only)):
    for k, o in src.items():
        f = o['first']; last = o['follow'][-1] if o['follow'] else f
        allc = ' '.join([f['comments']] + [x['comments'] for x in o['follow']])
        pos, men = pathogens(allc)
        fk = f['file'][:-4]
        recs.append(dict(
            idsp_uid=f['uid'], report_year=f['year'], report_week=f['week'],
            first_seen_in=(f['section'] if kind == 'reported' else 'follow_up_only'),
            state=f['state'], state_as_written=f['state_raw'], district_as_written=f['district_raw'],
            disease=f['disease'], disease_group=GROUP.get(f['disease'], 'Other or unclassified'), disease_as_written=f['disease_raw'], disease_source=f['disease_source'],
            cases=f['cases'], deaths=f['deaths'], date_start=f['date_start'], date_reported=f['date_report'], status=f['status'],
            cases_latest=last['cases'], deaths_latest=last['deaths'], status_latest=last['status'], n_follow_ups=len(o['follow']),
            pathogens_positive='; '.join(pos), pathogens_mentioned='; '.join(men),
            comments=f['comments'], report_page=f['page'], report_url=url_of.get(fk, ''),
        ))
recs.sort(key=lambda x: (x['report_year'], x['report_week'], x['report_page'], x['state'], x['district_as_written']))
for i, x in enumerate(recs, 1): x['outbreak_id'] = f'IAI-OB-{i:06d}'
cols = ['outbreak_id'] + [c for c in recs[0] if c != 'outbreak_id']
os.makedirs(OUTD, exist_ok=True)
with open(f'{OUTD}/idsp_outbreaks_{VER}.csv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, fieldnames=cols); w.writeheader(); w.writerows(recs)

# report index with validation against the stated outbreak count
prim_by_file = Counter(r['file'][:-4] for r in rows if r['section'] in ('this_week', 'late_report'))
idx = []
for m in sorted(manifest, key=lambda m: (m['year'], int(m['week']))):
    k = f"{m['year']}_{int(m['week']):02d}"; s = stats.get(k)
    idx.append(dict(report_year=m['year'], report_week=int(m['week']), report_url=m['url'], downloaded='yes' if s is not None else 'no',
                    parse_error=(s or {}).get('error', ''), stated_outbreaks=(s or {}).get('n_stated'), parsed_new_rows=prim_by_file.get(k, 0),
                    parsed_follow_up_rows=((s or {}).get('sections') or {}).get('follow_up', 0)))
with open(f'{OUTD}/idsp_report_index_{VER}.csv', 'w', newline='') as fo:
    w = csv.DictWriter(fo, fieldnames=list(idx[0])); w.writeheader(); w.writerows(idx)

val = [x for x in idx if x['stated_outbreaks'] is not None and x['downloaded'] == 'yes']
exact = sum(1 for x in val if x['parsed_new_rows'] == x['stated_outbreaks'])
near = sum(1 for x in val if abs(x['parsed_new_rows'] - x['stated_outbreaks']) <= 2)
summary = dict(
    rows_parsed=len(rows), outbreaks=len(recs), reported=len(outb), follow_up_only=len(fu_only), duplicate_primary_rows=dups,
    follow_ups_matched=sum(len(o['follow']) for o in outb.values()), follow_ups_unmatched=len(unmatched),
    reports_listed=len(manifest), reports_downloaded=sum(1 for x in idx if x['downloaded'] == 'yes'),
    reports_with_stated_count=len(val), stated_total=sum(x['stated_outbreaks'] for x in val), parsed_total_in_those=sum(x['parsed_new_rows'] for x in val),
    exact_match=exact, within_2=near, uid_codes=CODE,
    no_state=sum(1 for x in recs if not x['state']), unclassified=sum(1 for x in recs if x['disease'] == 'Other or unclassified'),
    year_range=[min(x['report_year'] for x in recs), max(x['report_year'] for x in recs)],
    by_group=Counter(x['disease_group'] for x in recs).most_common(), by_disease=Counter(x['disease'] for x in recs).most_common(25),
    by_year=sorted(Counter(x['report_year'] for x in recs).items()), states=len(set(x['state'] for x in recs if x['state'])),
    with_pathogen_positive=sum(1 for x in recs if x['pathogens_positive']), disease_inferred=sum(1 for x in recs if x['disease_source'] != 'as written'),
    pathogen_positive_top=Counter(p for x in recs for p in x['pathogens_positive'].split('; ') if p).most_common(15),
)
json.dump(summary, open(f'{B}/parsed/outbreak_summary.json', 'w'), indent=1, default=str)
print(json.dumps({k: v for k, v in summary.items() if k not in ('uid_codes', 'by_disease')}, default=str))
