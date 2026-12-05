"""Indian states, their zones, and name aliases used to place studies.
Part of Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
"""
import re


STATES = ['Andhra Pradesh','Arunachal Pradesh','Assam','Bihar','Chhattisgarh','Goa','Gujarat','Haryana','Himachal Pradesh','Jharkhand',
 'Karnataka','Kerala','Madhya Pradesh','Maharashtra','Manipur','Meghalaya','Mizoram','Nagaland','Odisha','Punjab','Rajasthan','Sikkim',
 'Tamil Nadu','Telangana','Tripura','Uttar Pradesh','Uttarakhand','West Bengal','Andaman and Nicobar Islands','Chandigarh',
 'Dadra and Nagar Haveli and Daman and Diu','Delhi','Jammu and Kashmir','Ladakh','Lakshadweep','Puducherry']


ALIAS = {'orissa':'Odisha','pondicherry':'Puducherry','j&k':'Jammu and Kashmir','jammu & kashmir':'Jammu and Kashmir','kashmir':'Jammu and Kashmir',
 'jammu':'Jammu and Kashmir','new delhi':'Delhi','nct of delhi':'Delhi','uttaranchal':'Uttarakhand','bombay':'Maharashtra','madras':'Tamil Nadu',
 'calcutta':'West Bengal','bangalore':'Karnataka','bengaluru':'Karnataka','mysore':'Karnataka','mysuru':'Karnataka','manipal':'Karnataka',
 'mangalore':'Karnataka','mangaluru':'Karnataka','belgaum':'Karnataka','belagavi':'Karnataka','hubli':'Karnataka','davangere':'Karnataka','kolar':'Karnataka',
 'vellore':'Tamil Nadu','chennai':'Tamil Nadu','coimbatore':'Tamil Nadu','madurai':'Tamil Nadu','salem':'Tamil Nadu','tirunelveli':'Tamil Nadu','puducherry':'Puducherry',
 'mumbai':'Maharashtra','pune':'Maharashtra','nagpur':'Maharashtra','wardha':'Maharashtra','sevagram':'Maharashtra','aurangabad':'Maharashtra','nashik':'Maharashtra','ratnagiri':'Maharashtra','sangli':'Maharashtra','kolhapur':'Maharashtra',
 'kolkata':'West Bengal','burdwan':'West Bengal','darjeeling':'West Bengal','siliguri':'West Bengal',
 'lucknow':'Uttar Pradesh','gorakhpur':'Uttar Pradesh','varanasi':'Uttar Pradesh','kanpur':'Uttar Pradesh','aligarh':'Uttar Pradesh','agra':'Uttar Pradesh','allahabad':'Uttar Pradesh','prayagraj':'Uttar Pradesh','meerut':'Uttar Pradesh','noida':'Uttar Pradesh',
 'chandigarh':'Chandigarh','pgimer':'Chandigarh','amritsar':'Punjab','ludhiana':'Punjab','patiala':'Punjab','faridkot':'Punjab',
 'jaipur':'Rajasthan','jodhpur':'Rajasthan','bikaner':'Rajasthan','udaipur':'Rajasthan','ajmer':'Rajasthan','kota':'Rajasthan',
 'dehradun':'Uttarakhand','rishikesh':'Uttarakhand','haldwani':'Uttarakhand','srinagar':'Jammu and Kashmir','shimla':'Himachal Pradesh',
 'bhubaneswar':'Odisha','cuttack':'Odisha','rourkela':'Odisha','berhampur':'Odisha','sambalpur':'Odisha','burla':'Odisha',
 'patna':'Bihar','raxaul':'Bihar','ranchi':'Jharkhand','jamshedpur':'Jharkhand','dhanbad':'Jharkhand',
 'raipur':'Chhattisgarh','bilaspur':'Chhattisgarh','ambikapur':'Chhattisgarh','bastar':'Chhattisgarh','jagdalpur':'Chhattisgarh',
 'bhopal':'Madhya Pradesh','indore':'Madhya Pradesh','jabalpur':'Madhya Pradesh','gwalior':'Madhya Pradesh','rewa':'Madhya Pradesh',
 'ahmedabad':'Gujarat','surat':'Gujarat','vadodara':'Gujarat','rajkot':'Gujarat','jamnagar':'Gujarat',
 'hyderabad':'Telangana','secunderabad':'Telangana','warangal':'Telangana','visakhapatnam':'Andhra Pradesh','vijayawada':'Andhra Pradesh','tirupati':'Andhra Pradesh','guntur':'Andhra Pradesh','kurnool':'Andhra Pradesh','anantapur':'Andhra Pradesh',
 'thiruvananthapuram':'Kerala','trivandrum':'Kerala','kochi':'Kerala','cochin':'Kerala','kozhikode':'Kerala','calicut':'Kerala','thrissur':'Kerala','kottayam':'Kerala','alappuzha':'Kerala',
 'guwahati':'Assam','dibrugarh':'Assam','tezpur':'Assam','silchar':'Assam','jorhat':'Assam','agartala':'Tripura','imphal':'Manipur','shillong':'Meghalaya','aizawl':'Mizoram','gangtok':'Sikkim',
 'port blair':'Andaman and Nicobar Islands','andaman':'Andaman and Nicobar Islands','goa':'Goa','delhi':'Delhi','aiims':'Delhi'}


ZONE = {'Tamil Nadu':'South','Kerala':'South','Karnataka':'South','Andhra Pradesh':'South','Telangana':'South','Puducherry':'South','Lakshadweep':'South','Andaman and Nicobar Islands':'South',
 'Maharashtra':'West','Gujarat':'West','Goa':'West','Dadra and Nagar Haveli and Daman and Diu':'West',
 'Rajasthan':'North','Punjab':'North','Haryana':'North','Chandigarh':'North','Uttarakhand':'North','Uttar Pradesh':'North','Delhi':'North','Himachal Pradesh':'North','Jammu and Kashmir':'North','Ladakh':'North',
 'Chhattisgarh':'Central','Madhya Pradesh':'Central','Bihar':'East','Odisha':'East','West Bengal':'East','Jharkhand':'East',
 'Assam':'North East','Tripura':'North East','Arunachal Pradesh':'North East','Manipur':'North East','Meghalaya':'North East','Mizoram':'North East','Nagaland':'North East','Sikkim':'North East'}


def find_state(text):
    t = (text or '').lower()
    hits = [s for s in STATES if s.lower() in t]
    if len(hits) == 1: return hits[0]
    if len(hits) > 1: return 'multiple'
    for k, v in ALIAS.items():
        if re.search(r'\b' + re.escape(k) + r'\b', t): return v
    return ''


def num(s):
    s = s.replace(',', '').strip()
    try: return float(s)
    except: return None


def period_split(p):
    p = (p or '').strip()
    m = re.match(r'(\d{4})(?:-(\d{2}))?\s*(?:to|-|–)\s*(\d{4})(?:-(\d{2}))?', p)
    if m:
        a = m.group(1) + ('-' + m.group(2) if m.group(2) else '')
        b = m.group(3) + ('-' + m.group(4) if m.group(4) else '')
        return a, b
    m = re.match(r'(\d{4})(?:-(\d{2}))?$', p)
    if m:
        a = m.group(1) + ('-' + m.group(2) if m.group(2) else ''); return a, a
    return '', ''
