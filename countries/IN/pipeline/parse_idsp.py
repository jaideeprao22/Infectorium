# Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
import pdfplumber, re, os
from collections import OrderedDict

DATE = re.compile(r'^(\d{1,2})[./-]+(\d{1,2})[./-]+(\d{2,4})$')
UID = re.compile(r'([A-Z]{2,3})\s*/\s*([A-Z]{2,4})\s*/\s*(20\d\d)\s*/\s*(\d{1,2})\s*/\s*(\d{1,5})')
STATUS = re.compile(r'under\s*-?\s*(control|surveillance|investigation)|controlled|contained|resolved|closed', re.I)
SERIAL = re.compile(r'^\(?\s*(?:[ivxlcdm]{1,6}|\d{1,3})\s*[.)]?\s*$', re.I)
LEAD = re.compile(r'^\(?\s*(?:[ivxlcdm]{1,6}|\d{1,3})\s*[.)]\s*|^(?:[ivxlcdm]{1,6})\s+(?=[A-Z])', re.I)
NUM = re.compile(r'^(\d{1,6})$')
PAIR = re.compile(r'^(\d{1,6})\s*/\s*(\d{1,6})$')

STATES = ['Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand','Karnataka','Kerala',
 'Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim','Tamil Nadu','Telangana','Tripura',
 'Uttar Pradesh','Uttarakhand','West Bengal','Andaman and Nicobar Islands','Chandigarh','Dadra and Nagar Haveli and Daman and Diu','Delhi','Jammu and Kashmir',
 'Ladakh','Lakshadweep','Puducherry']
ALIAS = {'orissa':'Odisha','uttaranchal':'Uttarakhand','pondicherry':'Puducherry','jammuandkashmir':'Jammu and Kashmir','jammukashmir':'Jammu and Kashmir','jk':'Jammu and Kashmir',
 'andamanandnicobar':'Andaman and Nicobar Islands','andamannicobar':'Andaman and Nicobar Islands','andamanandnicobarisland':'Andaman and Nicobar Islands','an':'Andaman and Nicobar Islands',
 'damananddiu':'Dadra and Nagar Haveli and Daman and Diu','dadraandnagarhaveli':'Dadra and Nagar Haveli and Daman and Diu','dnhdd':'Dadra and Nagar Haveli and Daman and Diu',
 'dadranagarhaveli':'Dadra and Nagar Haveli and Daman and Diu','nctofdelhi':'Delhi','newdelhi':'Delhi','tamilnadu':'Tamil Nadu','chattisgarh':'Chhattisgarh','chhatisgarh':'Chhattisgarh'}
SKEY = {re.sub(r'[^a-z]', '', s.lower()): s for s in STATES}
SKEY.update(ALIAS)

def canon_state(s):
    k = re.sub(r'[^a-z]', '', (s or '').lower().replace('&', 'and'))
    if not k: return ''
    if k in SKEY: return SKEY[k]
    for kk, v in SKEY.items():
        if len(kk) > 4 and (k.startswith(kk) or kk.startswith(k)) and abs(len(k) - len(kk)) <= 3: return v
    return ''

DIS = [('diarr', 'Acute diarrhoeal disease'), ('foodpoison', 'Food poisoning'), ('mushroom', 'Mushroom poisoning'), ('gastro', 'Acute gastroenteritis'),
 ('cholera', 'Cholera'), ('shigell', 'Shigellosis'), ('dysent', 'Dysentery'), ('amoeb', 'Amoebiasis'), ('typhoid', 'Typhoid or enteric fever'), ('enteric', 'Typhoid or enteric fever'),
 ('hepatitise', 'Hepatitis E'), ('hepatitisa', 'Hepatitis A'), ('hepatitis', 'Viral hepatitis'), ('jaundice', 'Viral hepatitis'),
 ('chickenpox', 'Chickenpox'), ('chickenpos', 'Chickenpox'), ('varicella', 'Chickenpox'), ('measles', 'Measles'), ('rubella', 'Rubella'), ('mumps', 'Mumps'),
 ('diphther', 'Diphtheria'), ('pertussis', 'Pertussis'), ('whooping', 'Pertussis'), ('dengue', 'Dengue'), ('chikun', 'Chikungunya'), ('zika', 'Zika'),
 ('malaria', 'Malaria'), ('japanese', 'Japanese encephalitis'), ('aes', 'Acute encephalitis syndrome'), ('encephal', 'Acute encephalitis syndrome'),
 ('lepto', 'Leptospirosis'), ('scrub', 'Scrub typhus'), ('rickett', 'Rickettsial infection'), ('kyasanur', 'Kyasanur forest disease'), ('kfd', 'Kyasanur forest disease'),
 ('monkeyfever', 'Kyasanur forest disease'), ('crimean', 'Crimean-Congo haemorrhagic fever'), ('cchf', 'Crimean-Congo haemorrhagic fever'), ('nipah', 'Nipah virus disease'),
 ('anthrax', 'Anthrax'), ('brucell', 'Brucellosis'), ('plague', 'Plague'), ('kala', 'Kala-azar'), ('leishman', 'Kala-azar'), ('rabies', 'Rabies or animal bite'),
 ('dogbite', 'Rabies or animal bite'), ('animalbite', 'Rabies or animal bite'), ('h1n1', 'Influenza'), ('influenza', 'Influenza'), ('ili', 'Influenza-like illness'),
 ('covid', 'COVID-19'), ('monkeypox', 'Mpox'), ('mpox', 'Mpox'), ('handfoot', 'Hand, foot and mouth disease'), ('hfmd', 'Hand, foot and mouth disease'),
 ('conjunctiv', 'Conjunctivitis'), ('pneumon', 'Acute respiratory infection or pneumonia'), ('respir', 'Acute respiratory infection or pneumonia'), ('ari', 'Acute respiratory infection or pneumonia'),
 ('fever', 'Fever, cause unspecified'), ('pyrexia', 'Fever, cause unspecified'), ('puo', 'Fever, cause unspecified'), ('poison', 'Other poisoning'), ('scabies', 'Scabies'),
 ('tetanus', 'Tetanus'), ('polio', 'Acute flaccid paralysis or polio'), ('afp', 'Acute flaccid paralysis or polio'), ('meningit', 'Meningitis'), ('meningo', 'Meningitis')]

def canon_disease(s):
    k = re.sub(r'[^a-z0-9]', '', (s or '').lower())
    for frag, name in DIS:
        if frag in ('ari', 'ili', 'aes', 'kfd', 'afp', 'puo') and not re.search(r'\b' + frag + r'\b', (s or '').lower()): continue
        if frag in k: return name
    return 'Other or unclassified'

def norm_date(s):
    t = re.sub(r'\s+', '', s or '')
    m = DATE.match(t)
    if not m: return ''
    d, mo, y = int(m.group(1)), int(m.group(2)), m.group(3)
    y = int(y) if len(y) == 4 else 2000 + int(y)
    if not (1 <= d <= 31 and 1 <= mo <= 12 and 2008 <= y <= 2027): return ''
    return f'{y:04d}-{mo:02d}-{d:02d}'

def clean_num(c):
    c2 = re.sub(r'\(.*?\)|[#*@$^]|cumul\s*ative|cases?|deaths?', '', c, flags=re.I).strip()
    return c2 if (NUM.match(c2) or PAIR.match(c2)) else c

def parse_row(cells):
    cells = [clean_num(re.sub(r'\s+', ' ', (c or '')).strip()) for c in cells]
    nz = [(i, c) for i, c in enumerate(cells) if c]
    if len(nz) < 4: return None
    dates = [(i, norm_date(c)) for i, c in nz if len(c) <= 20 and norm_date(c)]
    if not dates: return None
    d0 = dates[0][0]
    pre = [(i, c) for i, c in nz if i < d0]
    uid = ''
    for i, c in nz[:3]:
        m = UID.search(c)
        if m: uid = '/'.join(m.groups()); break
    nums = [(i, c) for i, c in pre if NUM.match(c) or PAIR.match(c) or c.lower() in ('nil', 'na', 'n.a.', '-')]
    # drop a leading serial number (it sits before any text cell)
    texts = [(i, c) for i, c in pre if not (NUM.match(c) or PAIR.match(c) or c.lower() in ('nil', 'na', 'n.a.', '-')) and not UID.search(c)]
    if nums and texts and nums[0][0] < texts[0][0]: nums = [x for x in nums if x[0] > texts[0][0]]
    texts = [(i, c) for i, c in texts if not SERIAL.match(c)]
    cases = deaths = None
    if nums:
        c0 = nums[0][1]
        if PAIR.match(c0):
            a, b = PAIR.match(c0).groups(); cases, deaths = int(a), int(b)
        else:
            cases = int(c0) if NUM.match(c0) else None
            if len(nums) > 1:
                c1 = nums[1][1]; deaths = int(c1) if NUM.match(c1) else (0 if c1.lower() == 'nil' else None)
    if not texts: return None
    disease_raw = LEAD.sub('', texts[-1][1]).strip()
    rest = [c for _, c in texts[:-1]]
    state_raw = district_raw = ''
    for c in rest:
        if canon_state(c) and not state_raw: state_raw = c
        else: district_raw = (district_raw + ' ' + c).strip() if district_raw else c
    post = [(i, c) for i, c in nz if i > d0]
    report = ''
    for i, c in post:
        if len(c) <= 20 and norm_date(c): report = norm_date(c); break
    status = next((c for _, c in post if STATUS.search(c) and len(c) < 40), '')
    comments = max([c for _, c in post if len(c) > 40] or [''], key=len)
    return OrderedDict(uid=uid, state_raw=state_raw, district_raw=district_raw, disease_raw=disease_raw, cases=cases, deaths=deaths,
                       date_start=dates[0][1], date_report=report, status=status, comments=comments)

HEAD_LATE = re.compile(r'previous\s+weeks?\s+reported\s+late', re.I)
HEAD_FOLLOW = re.compile(r'follow[\s-]*up\s+of\s+(disease\s+)?(alerts|outbreaks)', re.I)

def parse_pdf(fn):
    out, n_stated = [], None
    with pdfplumber.open(fn) as pdf:
        section = 'this_week'; last_state = ''; last_district = ''
        for pi, page in enumerate(pdf.pages):
            txt = page.extract_text() or ''
            if n_stated is None:
                m = re.search(r'\(N\s*=\s*(\d+)\)', txt)
                if m: n_stated = int(m.group(1))
            tables = page.find_tables()
            heads = []
            for ln in page.extract_text_lines():
                if HEAD_FOLLOW.search(ln['text']): heads.append((ln['top'], 'follow_up'))
                elif HEAD_LATE.search(ln['text']): heads.append((ln['top'], 'late_report'))
            heads.sort()
            for t in sorted(tables, key=lambda t: t.bbox[1]):
                ext = t.extract()
                for ri, row in enumerate(ext):
                    try: rtop = t.rows[ri].bbox[1]
                    except Exception: rtop = t.bbox[1]
                    sec = section
                    for top, name in heads:
                        if top <= rtop + 1: sec = name
                    r = parse_row(row)
                    if not r: continue
                    if r['state_raw']: last_state = r['state_raw']
                    else: r['state_raw'] = last_state
                    if r['district_raw']: last_district = r['district_raw']
                    else: r['district_raw'] = last_district
                    r['section'] = sec; r['page'] = pi + 1
                    out.append(r)
            if heads: section = heads[-1][1]
    return out, n_stated
