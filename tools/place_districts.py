"""Place each district name in the India outbreak table on the map.
Reads countries/IN/data/idsp_outbreaks_v0.1.csv, writes countries/IN/data/district_points_v0.1.csv.
A district is placed at the town of the same name, or at its headquarters town (HQ list below), using the
GeoNames town list (CC BY 4.0, through the geonamescache package). Names that match neither stay unplaced
and the website draws them at the state centre. Run from the repository root: python tools/place_districts.py
Part of Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
"""
import csv, collections, difflib, os, re, unicodedata
import geonamescache

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN = os.path.join(ROOT, 'countries', 'IN', 'data')

# GeoNames first-level codes for India
A={'01':'Andaman and Nicobar Islands','02':'Andhra Pradesh','03':'Assam','05':'Chandigarh','07':'Delhi','09':'Gujarat','10':'Haryana','11':'Himachal Pradesh','12':'Jammu and Kashmir','13':'Kerala','14':'Lakshadweep','16':'Maharashtra','17':'Manipur','18':'Meghalaya','19':'Karnataka','20':'Nagaland','21':'Odisha','22':'Puducherry','23':'Punjab','24':'Rajasthan','25':'Tamil Nadu','26':'Tripura','28':'West Bengal','29':'Sikkim','30':'Arunachal Pradesh','31':'Mizoram','33':'Goa','34':'Bihar','35':'Madhya Pradesh','36':'Uttar Pradesh','37':'Chhattisgarh','38':'Jharkhand','39':'Uttarakhand','40':'Telangana','41':'Ladakh','52':'Dadra and Nagar Haveli and Daman and Diu'}


def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    s=re.sub(r'\b(district|dist|city|urban|rural|corporation|municipal|town)\b',' ',s)
    s=re.sub(r'[^a-z]','',s)
    return s.replace('oo','u').replace('ee','i').replace('th','t').replace('dh','d').replace('aa','a').replace('w','v').replace('y','i').replace('ph','f')


gc=geonamescache.GeonamesCache(min_city_population=5000)
by=collections.defaultdict(dict)
for c in sorted(gc.get_cities().values(), key=lambda c:c['population']):
    if c['countrycode']!='IN' or c['admin1code'] not in A: continue
    st=A[c['admin1code']]
    for n in [c['name']]+[a for a in c['alternatenames'] if a.isascii()]:
        k=norm(n)
        if len(k)>=3: by[st][k]=(round(c['latitude'],3),round(c['longitude'],3))
    by[st][norm(c['name'])]=(round(c['latitude'],3),round(c['longitude'],3))

# District name pieces (after spelling is flattened by norm) and the headquarters town to use
HQ=[('vaianad','Kalpetta'),('singhbhum|vest','Chaibasa'),('singhbum|vest','Chaibasa'),('singhbhum|east','Jamshedpur'),('singhbum|east','Jamshedpur'),('singbhum|east','Jamshedpur'),('singbhum|vest','Chaibasa'),('birbhum','Suri'),('raigad','Alibag'),
('parganas|sout','Baruipur'),('paraganas|sout','Baruipur'),('parganas|nort','Barasat'),('paraganas|nort','Barasat'),('nalanda','Bihar Sharif'),('darvad','Hubli'),('sonitpur','Tezpur'),('siddartnagar','Bansi'),('sabarkant','Himatnagar'),('kamrup','Guwahati'),
('vaishali','Hajipur'),('prakasam','Ongole'),('rohtas','Sasaram'),('kalahandi','Bhawanipatna'),('banaskant','Palanpur'),('medinipur|purba','Tamluk'),('medinipur|east','Tamluk'),('khasihills|east','Shillong'),('cachar','Silchar'),('panchmahal','Godhra'),
('saraikela','Saraikela'),('seraikela','Saraikela'),('medinipur|paschim','Medinipur'),('medinipur|vest','Medinipur'),('sindudurg','Kudal'),('papumpare','Itanagar'),('chirang','Bongaigaon'),('kutch','Bhuj'),('kachchh','Bhuj'),('nagarhaveli','Silvassa'),('daman','Daman'),
('bardaman','Barddhaman'),('burdvan','Barddhaman'),('barddaman','Barddhaman'),('nimuch','Neemuch'),('nimach','Neemuch'),('bhojpur','Arrah'),('barabanki','Nawabganj'),('narmada','Rajpipla'),('janjgir','Janjgir'),('kannad|dakshin','Mangalore'),('kandamal','Phulbani'),
('goa|sout','Margao'),('goa|nort','Panaji'),('siang|vest','Along'),('jaintia','Jowai'),('chamoli','Gopeshwar'),('champaran|vest','Bettiah'),('champaran|pashchim','Bettiah'),('champaran|paschim','Bettiah'),('champaran|east','Motihari'),('champaran|purb','Motihari'),
('dimahasao','Haflong'),('charaideo','Sonari'),('rudrapraiag','Rudraprayag'),('kurukshetra','Thanesar'),('kameng|east','Seppa'),('kameng|vest','Bomdila'),('badvani','Barwani'),('darrang','Mangaldoi'),('sivasagar','Sibsagar'),('sibsagar','Sibsagar'),
('dinajpur|dakshin','Balurghat'),('dinajpur|sout','Balurghat'),('dinajpur|uttar','Raiganj'),('dinajpur|nort','Raiganj'),('imfal','Imphal'),('tapi','Vyara'),('karbiangl','Diphu'),('nimar|east','Khandwa'),('nimar|vest','Khargone'),('kannad|uttar','Karwar'),
('kaushambi','Manjhanpur'),('khasihills|vest','Nongstoin'),('kodagu','Madikeri'),('shravasti','Bhinga'),('mevat','Nuh'),('garhval|pauri','Pauri'),('paurigar','Pauri'),('baksa','Nalbari'),('saran','Chapra'),('ribhoi','Nongpoh'),('satiasai','Puttaparthi'),
('udamsingh','Rudrapur'),('girsomnat','Veraval'),('garohills|vest','Tura'),('garohills|east','Williamnagar'),('garohills|sout','Baghmara'),('lohit','Tezu'),('vijaianagar','Hospet'),('fatehgarhsahib','Sirhind'),('ambedkarnagar','Akbarpur'),('tripura|nort','Dharmanagar'),
('tripura|vest','Agartala'),('tripura|sout','Belonia'),('boud','Boudh'),('kabirdam','Kawardha'),('kavarda','Kawardha'),('nuapada','Nuapada'),('budgam','Badgam'),('leh','Leh'),('ballia','Ballia'),('bisvanat','Biswanath Chariali'),('dalai','Ambasa'),
('siang|upper','Yingkiong'),('siang|east','Pasighat'),('shahidbhagatsingh','Nawanshahr'),('navanshahr','Nawanshahr'),('arvalli','Modasa'),('aravalli','Modasa'),('dvarka','Khambhalia'),('mahisagar','Lunavada'),('allurisita','Paderu'),('subansiri|lover','Ziro'),
('subansiri|upper','Daporijo'),('unakoti','Kailashahar'),('nilgiri','Ooty'),('gajapati','Paralakhemundi'),('sikkim|east','Gangtok'),('sikkim|sout','Namchi'),('sikkim|vest','Gyalshing'),('sikkim|nort','Mangan'),('agarmalva','Agar'),('gomati','Udaipur'),
('ravidasnagar','Bhadohi'),('rangaredd','Hyderabad'),('tirupati','Tirupati'),('godavari|east','Kakinada'),('godavari|vest','Eluru'),('konasima','Amalapuram'),('ntr','Vijayawada'),('krishna','Machilipatnam'),('spsr','Nellore'),('potti','Nellore'),('isr','Kadapa'),('kadapa','Kadapa'),('cuddapah','Kadapa'),
('anantapur','Anantapur'),('visakha','Visakhapatnam'),('vizian','Vizianagaram'),('delhi','Delhi'),('mumbai','Mumbai'),('bangalore','Bengaluru'),('bengaluru','Bengaluru'),('ahmedabad','Ahmedabad'),('kolkata','Kolkata'),('chennai','Chennai'),('puduch','Puducherry'),('pondich','Puducherry'),('karaikal','Karaikal'),
('kanikumari','Nagercoil'),('kaniakumari','Nagercoil'),('nagapattinam','Nagapattinam'),('tirunelveli','Tirunelveli'),('tutukudi','Thoothukudi'),('tutukkudi','Thoothukudi'),('idukki','Painavu'),('malappuram','Malappuram'),('kasaragod','Kasaragod'),('patanamtitta','Pathanamthitta'),
('surguja','Ambikapur'),('sarguja','Ambikapur'),('bastar','Jagdalpur'),('koria','Baikunthpur'),('korea','Baikunthpur'),('dantevada','Dantewara'),('maiurbhanj','Baripada'),('kendujhar','Kendujhar'),('keonjhar','Kendujhar'),('sundargarh','Sundargarh'),('koraput','Koraput'),('ganjam','Chatrapur'),('khorda','Khordha'),('khurda','Khordha'),
('pune','Pune'),('nashik','Nashik'),('tane','Thane'),('palghar','Palghar'),('gadchiroli','Gadchiroli'),('nandurbar','Nandurbar'),('dangs','Ahwa'),('dang','Ahwa'),('kheda','Nadiad'),('mehsana','Mahesana'),('mahesana','Mahesana'),('surendranagar','Surendranagar'),('bharuch','Bharuch'),('valsad','Valsad'),('navsari','Navsari'),
('kinnaur','Rekong Peo'),('lahaul','Keylong'),('sirmaur','Nahan'),('sirmour','Nahan'),('kangra','Dharamsala'),('tehri','Tehri'),('uttarkashi','Uttarkashi'),('pitoragarh','Pithoragarh'),('nainital','Nainital'),('haridvar','Haridwar'),('almora','Almora'),
('kargil','Kargil'),('anantnag','Anantnag'),('baramul','Baramula'),('kupvara','Kupwara'),('rajouri','Rajauri'),('rajauri','Rajauri'),('udampur','Udhampur'),('doda','Doda'),('kishtvar','Kishtwar'),('ramban','Ramban'),('reasi','Reasi'),('pulvama','Pulwama'),('shopian','Shupiyan'),('kulgam','Kulgam'),('ganderbal','Ganderbal'),('bandipor','Bandipura'),('samba','Samba'),('katua','Kathua'),
('kokrajhar','Kokrajhar'),('dubri','Dhubri'),('goalpara','Goalpara'),('barpeta','Barpeta'),('nagaon','Nagaon'),('golaghat','Golaghat'),('jorhat','Jorhat'),('dibrugarh','Dibrugarh'),('tinsukia','Tinsukia'),('lakhimpur','North Lakhimpur'),('demaji','Dhemaji'),('morigaon','Marigaon'),('hailakandi','Hailakandi'),('karimganj','Karimganj'),('udalguri','Udalguri'),('majuli','Jorhat'),('hojai','Hojai'),
('andaman','Port Blair'),('nicobar','Port Blair'),('lakshadvip','Kavaratti'),('mahe','Mahe'),('ianam','Yanam'),('diu','Diu'),('chandigarh','Chandigarh'),('aizavl','Aizawl'),('lunglei','Lunglei'),('champhai','Champhai'),('kohima','Kohima'),('dimapur','Dimapur'),('mokokchung','Mokokchung'),('tuensang','Tuensang'),('mon','Mon'),('vokha','Wokha'),('zunheboto','Zunheboto'),('phek','Phek'),
('tavang','Tawang'),('changlang','Changlang'),('tirap','Khonsa'),('dibangvallei','Roing'),('churachandpur','Churachandpur'),('toubal','Thoubal'),('bishnupur','Bishnupur'),('ukhrul','Ukhrul'),('chandel','Chandel'),('tamenglong','Tamenglong'),
('darjiling','Darjeeling'),('jalpaiguri','Jalpaiguri'),('kochbihar','Koch Bihar'),('cuchbihar','Koch Bihar'),('murshidabad','Baharampur'),('nadia','Krishnanagar'),('hugli','Chunchura'),('hugl','Chunchura'),('haora','Haora'),('hovrah','Haora'),('bankura','Bankura'),('puruli','Puruliya'),('maldah','Ingraj Bazar'),('malda','Ingraj Bazar'),('alipurduar','Alipurduar'),('jhargram','Jhargram'),('kalimpong','Kalimpong')]

allk = collections.defaultdict(list)
for st, d in by.items():
    for k, v in d.items():
        allk[k].append((st, v))
NEAR = {'Andhra Pradesh': ['Telangana'], 'Telangana': ['Andhra Pradesh'], 'Jammu and Kashmir': ['Ladakh'], 'Ladakh': ['Jammu and Kashmir'],
        'Uttar Pradesh': ['Uttarakhand'], 'Bihar': ['Jharkhand'], 'Madhya Pradesh': ['Chhattisgarh']}


def find(st, name):
    k = norm(name)
    for s in [st] + NEAR.get(st, []):
        if k in by.get(s, {}):
            return by[s][k]
    if len(k) >= 4:
        for s in [st] + NEAR.get(st, []):
            m = difflib.get_close_matches(k, list(by.get(s, {})), 1, 0.86)
            if m:
                return by[s][m[0]]
    return None


def main():
    rows = list(csv.DictReader(open(os.path.join(IN, 'idsp_outbreaks_v0.1.csv'), encoding='utf8')))
    pairs = collections.Counter((r['state'], r['district_as_written']) for r in rows)
    out, placed = [], 0
    for (st, d), n in sorted(pairs.items()):
        hit, how = find(st, d), 'town of the same name'
        if not hit:
            k = norm(d)
            for key, town in HQ:
                if all(p in k for p in key.split('|')):
                    one = allk.get(norm(town), [])
                    hit, how = find(st, town) or (one[0][1] if len(one) == 1 else None), 'district headquarters: ' + town
                    break
        if hit:
            placed += n
        out.append({'state': st, 'district_as_written': d, 'lat': hit[0] if hit else '', 'lon': hit[1] if hit else '',
                    'placed_by': how if hit else 'unplaced (drawn at the state centre)', 'outbreaks': n})
    with open(os.path.join(IN, 'district_points_v0.1.csv'), 'w', newline='', encoding='utf8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    print(f'{len(out)} district names, {placed} of {len(rows)} outbreaks placed at a town ({100 * placed / len(rows):.1f}%)')


if __name__ == '__main__':
    main()
