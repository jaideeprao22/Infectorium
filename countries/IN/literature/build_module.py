"""Turn the screening answers for one study module into its study, result and screening-log tables.

Usage (from this folder):
  python build_module.py hepatitis RECORDS.json ANSWERS.csv OUT_DIR [--fever FEVER_STUDIES.csv] [--also OTHER_STUDIES.csv] [--dois DOIS.json] [--dup DUPLICATES.json]
  python build_module.py vectorborne ...

RECORDS.json: {pmid: {title, abstract, journal, year, doi, first_author, pubtypes}} as fetched from PubMed.
ANSWERS.csv: one row per record (id = PMID) with the reader's fields: status, inc, why, place, period, pop, care, size, tests, res, flags, quote.
Part of Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
"""
import ast, csv, json, os, re, sys
from collections import Counter, OrderedDict, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from india_places import ZONE, find_state, num, period_split

VER = 'v0.1'
MODULES = {
    'hepatitis': dict(prefix='HEI', groups={
        'virus': ['hav', 'hev', 'hbv', 'hcv', 'hdv', 'ebv', 'cmv', 'hsv', 'dengue', 'other_virus'],
        'bacterium': ['leptospira', 'scrub_typhus', 'salmonella_typhi'],
        'parasite': ['malaria'],
        'other': ['other_cause'],
        'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'hepatitis_a': 'hav', 'hepatitis_a_virus': 'hav', 'hepatitis_e': 'hev', 'hepatitis_e_virus': 'hev', 'hepatitis_b': 'hbv',
                 'hepatitis_b_virus': 'hbv', 'hepatitis_c': 'hcv', 'hepatitis_c_virus': 'hcv', 'hepatitis_d': 'hdv', 'hepatitis_delta': 'hdv',
                 'hepatitis_d_virus': 'hdv', 'hgv': 'other_virus', 'typhoid': 'salmonella_typhi', 's_typhi': 'salmonella_typhi', 'enteric_fever': 'salmonella_typhi',
                 'leptospirosis': 'leptospira', 'plasmodium': 'malaria', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection',
                 'non_a_e': 'no_pathogen', 'none': 'no_pathogen', 'unknown': 'no_pathogen'}),
    'vectorborne': dict(prefix='VEI', groups={
        'virus': ['dengue', 'chikungunya', 'zika', 'japanese_encephalitis', 'west_nile', 'other_arbovirus'],
        'serotype': ['denv1', 'denv2', 'denv3', 'denv4', 'denv_multiple'],
        'parasite': ['malaria'],
        'species': ['p_falciparum', 'p_vivax', 'p_mixed', 'p_other'],
        'bacterium': ['scrub_typhus', 'leptospira', 'salmonella_typhi'],
        'other': ['other_cause'],
        'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'den1': 'denv1', 'denv_1': 'denv1', 'den_1': 'denv1', 'den2': 'denv2', 'denv_2': 'denv2', 'den_2': 'denv2', 'den3': 'denv3', 'denv_3': 'denv3',
                 'den_3': 'denv3', 'den4': 'denv4', 'denv_4': 'denv4', 'den_4': 'denv4', 'chik': 'chikungunya', 'chikv': 'chikungunya', 'je': 'japanese_encephalitis',
                 'jev': 'japanese_encephalitis', 'wnv': 'west_nile', 'west_nile_virus': 'west_nile', 'pf': 'p_falciparum', 'pv': 'p_vivax', 'falciparum': 'p_falciparum',
                 'vivax': 'p_vivax', 'plasmodium_falciparum': 'p_falciparum', 'plasmodium_vivax': 'p_vivax', 'mixed_plasmodium': 'p_mixed', 'p_malariae': 'p_other',
                 'p_ovale': 'p_other', 'p_knowlesi': 'p_other', 'plasmodium': 'malaria', 'typhoid': 'salmonella_typhi', 's_typhi': 'salmonella_typhi',
                 'enteric_fever': 'salmonella_typhi', 'leptospirosis': 'leptospira', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection',
                 'zikv': 'zika', 'zika_virus': 'zika', 'dengue_virus': 'dengue', 'denv': 'dengue'},
        # a cohort belongs here only if it reports a mosquito-borne infection; fever cohorts tested for other causes belong to the fever module
        require=({'dengue', 'denv1', 'denv2', 'denv3', 'denv4', 'denv_multiple', 'chikungunya', 'zika', 'japanese_encephalitis', 'west_nile',
                  'other_arbovirus', 'malaria', 'p_falciparum', 'p_vivax', 'p_mixed', 'p_other'},
                 'fever cohort with no mosquito-borne infection reported (fever module scope)')),
}

MODULES.update({
    'encephalitis': dict(prefix='EEI', groups={
        'virus': ['japanese_encephalitis', 'dengue', 'hsv', 'enterovirus', 'chandipura', 'nipah', 'west_nile', 'measles', 'mumps', 'varicella_zoster', 'other_virus'],
        'bacterium': ['scrub_typhus', 's_pneumoniae', 'h_influenzae', 'n_meningitidis', 'other_bacteria', 'tuberculosis', 'leptospira'],
        'fungus': ['cryptococcus'], 'parasite': ['malaria'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'je': 'japanese_encephalitis', 'jev': 'japanese_encephalitis', 'hsv1': 'hsv', 'herpes_simplex': 'hsv', 'vzv': 'varicella_zoster', 'ev': 'enterovirus',
                 'chpv': 'chandipura', 'niv': 'nipah', 'pneumococcus': 's_pneumoniae', 'hib': 'h_influenzae', 'meningococcus': 'n_meningitidis', 'tb': 'tuberculosis',
                 'mtb': 'tuberculosis', 'tbm': 'tuberculosis', 'orientia': 'scrub_typhus', 'leptospirosis': 'leptospira', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'}),
    'zoonotic': dict(prefix='ZEI', groups={
        'bacterium': ['leptospira', 'scrub_typhus', 'spotted_fever', 'murine_typhus', 'rickettsia_other', 'q_fever', 'brucella', 'anthrax', 'plague', 'salmonella_typhi'],
        'virus': ['cchf', 'kfd', 'hantavirus', 'rabies', 'dengue'], 'parasite': ['malaria'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'leptospirosis': 'leptospira', 'orientia': 'scrub_typhus', 'brucellosis': 'brucella', 'coxiella': 'q_fever', 'kyasanur_forest_disease': 'kfd',
                 'crimean_congo_haemorrhagic_fever': 'cchf', 'sfg': 'spotted_fever', 'typhoid': 'salmonella_typhi', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'},
        require=({'leptospira', 'scrub_typhus', 'spotted_fever', 'murine_typhus', 'rickettsia_other', 'q_fever', 'brucella', 'anthrax', 'plague', 'cchf', 'kfd', 'hantavirus', 'rabies'},
                 'cohort with no zoonotic infection reported (fever module scope)')),
    'vaccinepreventable': dict(prefix='MEI', groups={
        'virus': ['measles', 'rubella', 'mumps', 'varicella_zoster', 'parvovirus_b19', 'hhv6', 'dengue', 'chikungunya', 'enterovirus', 'other_virus'],
        'bacterium': ['diphtheria', 'pertussis'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'chickenpox': 'varicella_zoster', 'vzv': 'varicella_zoster', 'varicella': 'varicella_zoster', 'parvovirus': 'parvovirus_b19', 'b19': 'parvovirus_b19',
                 'c_diphtheriae': 'diphtheria', 'b_pertussis': 'pertussis', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'},
        require=({'measles', 'rubella', 'mumps', 'varicella_zoster', 'diphtheria', 'pertussis'}, 'cohort with no vaccine-preventable infection reported')),
    'respiratory': dict(prefix='REI', groups={
        'virus': ['influenza', 'rsv', 'sars_cov_2', 'adenovirus', 'hmpv', 'rhinovirus', 'parainfluenza', 'bocavirus', 'coronavirus_other', 'other_virus'],
        'subtype': ['influenza_a', 'influenza_b', 'h1n1pdm09', 'h3n2'],
        'bacterium': ['s_pneumoniae', 'h_influenzae', 's_aureus', 'mycoplasma', 'chlamydophila', 'legionella', 'k_pneumoniae', 'tuberculosis', 'other_bacteria'],
        'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'flu': 'influenza', 'influenza_virus': 'influenza', 'flu_a': 'influenza_a', 'flu_b': 'influenza_b', 'a_h1n1pdm09': 'h1n1pdm09', 'h1n1': 'h1n1pdm09',
                 'a_h3n2': 'h3n2', 'covid19': 'sars_cov_2', 'covid_19': 'sars_cov_2', 'sarscov2': 'sars_cov_2', 'hrv': 'rhinovirus', 'piv': 'parainfluenza',
                 'pneumococcus': 's_pneumoniae', 'm_pneumoniae': 'mycoplasma', 'c_pneumoniae': 'chlamydophila', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'}),
    'entericfever': dict(prefix='TEI', groups={
        'bacterium': ['salmonella_typhi', 'salmonella_paratyphi_a', 'salmonella_paratyphi_b', 'salmonella_enteric', 'other_bacteria', 'scrub_typhus', 'leptospira'],
        'serology': ['typhoid_serology'], 'virus': ['dengue'], 'parasite': ['malaria'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'s_typhi': 'salmonella_typhi', 'typhi': 'salmonella_typhi', 'paratyphi_a': 'salmonella_paratyphi_a', 's_paratyphi_a': 'salmonella_paratyphi_a',
                 'paratyphi_b': 'salmonella_paratyphi_b', 'widal': 'typhoid_serology', 'enteric_fever': 'salmonella_enteric', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'},
        require=({'salmonella_typhi', 'salmonella_paratyphi_a', 'salmonella_paratyphi_b', 'salmonella_enteric', 'typhoid_serology'}, 'cohort with no enteric fever result')),
})
MODULES.update({
    'tuberculosis': dict(prefix='KEI', groups={
        'bacterium': ['tuberculosis', 'tb_clinical', 'ntm'], 'resistance': ['rifampicin_resistant'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'no_pathogen']},
        aliases={'tb': 'tuberculosis', 'mtb': 'tuberculosis', 'm_tuberculosis': 'tuberculosis', 'ptb': 'tuberculosis', 'eptb': 'tuberculosis', 'clinical_tb': 'tb_clinical',
                 'rr_tb': 'rifampicin_resistant', 'rif_resistance': 'rifampicin_resistant', 'mdr_tb': 'rifampicin_resistant', 'mdr': 'rifampicin_resistant', 'rr': 'rifampicin_resistant',
                 'mott': 'ntm', 'none': 'no_pathogen'},
        require=({'tuberculosis', 'tb_clinical', 'ntm', 'rifampicin_resistant'}, 'no tuberculosis result')),
    'sepsis': dict(prefix='SEI', groups={
        'summary': ['any_pathogen', 'contaminant', 'mixed_infection', 'no_pathogen'], 'organism': ['e_coli', 'k_pneumoniae', 'klebsiella_other', 'enterobacter', 'proteus', 'citrobacter', 'pseudomonas', 'acinetobacter', 's_aureus', 'cons', 'enterococcus', 'streptococcus', 's_pneumoniae', 'salmonella_typhi', 'burkholderia', 'candida', 'other_bacteria'], 'other': ['other_cause']},
        aliases={'escherichia_coli': 'e_coli', 'ecoli': 'e_coli', 'klebsiella_pneumoniae': 'k_pneumoniae', 'klebsiella': 'klebsiella_other', 'klebsiella_spp': 'klebsiella_other', 'pseudomonas_aeruginosa': 'pseudomonas', 'p_aeruginosa': 'pseudomonas', 'acinetobacter_baumannii': 'acinetobacter', 'a_baumannii': 'acinetobacter', 'staphylococcus_aureus': 's_aureus', 'mrsa': 's_aureus', 'cons': 'cons', 'conss': 'cons', 'coagulase_negative_staphylococci': 'cons', 'enterococci': 'enterococcus', 'enterococcus_spp': 'enterococcus', 'proteus_mirabilis': 'proteus', 'citrobacter_spp': 'citrobacter', 'enterobacter_spp': 'enterobacter', 'b_pseudomallei': 'burkholderia', 'burkholderia_pseudomallei': 'burkholderia', 'melioidosis': 'burkholderia', 'candida_spp': 'candida', 'candida_tropicalis': 'candida', 'candida_albicans': 'candida', 'candida_parapsilosis': 'candida', 'candida_glabrata': 'candida', 'staphylococcus_spp': 'other_bacteria', 'culture_positive': 'any_pathogen', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'polymicrobial': 'mixed_infection', 'none': 'no_pathogen', 'sterile': 'no_pathogen'}),
    'urinary': dict(prefix='UEI', groups={
        'summary': ['any_pathogen', 'asymptomatic_bacteriuria', 'mixed_infection', 'no_pathogen'], 'organism': ['e_coli', 'k_pneumoniae', 'klebsiella_other', 'enterobacter', 'proteus', 'citrobacter', 'pseudomonas', 'acinetobacter', 's_aureus', 'cons', 'enterococcus', 'streptococcus', 's_pneumoniae', 'salmonella_typhi', 'burkholderia', 'candida', 'other_bacteria'], 'resistance': ['esbl'], 'other': ['other_cause']},
        aliases={'escherichia_coli': 'e_coli', 'ecoli': 'e_coli', 'klebsiella_pneumoniae': 'k_pneumoniae', 'klebsiella': 'klebsiella_other', 'klebsiella_spp': 'klebsiella_other', 'pseudomonas_aeruginosa': 'pseudomonas', 'p_aeruginosa': 'pseudomonas', 'acinetobacter_baumannii': 'acinetobacter', 'a_baumannii': 'acinetobacter', 'staphylococcus_aureus': 's_aureus', 'mrsa': 's_aureus', 'cons': 'cons', 'conss': 'cons', 'coagulase_negative_staphylococci': 'cons', 'enterococci': 'enterococcus', 'enterococcus_spp': 'enterococcus', 'proteus_mirabilis': 'proteus', 'citrobacter_spp': 'citrobacter', 'enterobacter_spp': 'enterobacter', 'b_pseudomallei': 'burkholderia', 'burkholderia_pseudomallei': 'burkholderia', 'melioidosis': 'burkholderia', 'candida_spp': 'candida', 'candida_tropicalis': 'candida', 'candida_albicans': 'candida', 'candida_parapsilosis': 'candida', 'candida_glabrata': 'candida', 'staphylococcus_spp': 'other_bacteria', 'culture_positive': 'any_pathogen', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'polymicrobial': 'mixed_infection', 'none': 'no_pathogen', 'sterile': 'no_pathogen'}),
    'sti': dict(prefix='XEI', groups={
        'bacterium': ['syphilis', 'gonorrhoea', 'chlamydia', 'mycoplasma_genitalium', 'chancroid', 'lgv', 'donovanosis', 'bacterial_vaginosis'],
        'virus': ['hiv', 'hbv', 'hcv', 'hsv2', 'hpv'], 'parasite': ['trichomonas'], 'fungus': ['candidiasis'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'gonorrhea': 'gonorrhoea', 'n_gonorrhoeae': 'gonorrhoea', 'c_trachomatis': 'chlamydia', 'chlamydia_trachomatis': 'chlamydia', 't_vaginalis': 'trichomonas',
                 'trichomoniasis': 'trichomonas', 'gonorrhoeae': 'gonorrhoea', 'neisseria_gonorrhoeae': 'gonorrhoea', 'bv': 'bacterial_vaginosis', 'vvc': 'candidiasis', 'candida': 'candidiasis', 'hsv_2': 'hsv2', 'hsv': 'hsv2', 'hbsag': 'hbv',
                 'treponema_pallidum': 'syphilis', 'm_genitalium': 'mycoplasma_genitalium', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'}),
    'parasitic': dict(prefix='PEI', groups={
        'protozoa': ['leishmania', 'entamoeba', 'giardia', 'cryptosporidium', 'cyclospora', 'cystoisospora', 'blastocystis', 'toxoplasma', 'malaria'],
        'helminth': ['filaria', 'ascaris', 'hookworm', 'trichuris', 'strongyloides', 'enterobius', 'hymenolepis', 'taenia', 'cysticercosis'],
        'other': ['other_parasite', 'other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'kala_azar': 'leishmania', 'vl': 'leishmania', 'pkdl': 'leishmania', 'l_donovani': 'leishmania', 'microfilaria': 'filaria', 'mf': 'filaria', 'w_bancrofti': 'filaria',
                 'a_lumbricoides': 'ascaris', 'ancylostoma': 'hookworm', 't_trichiura': 'trichuris', 's_stercoralis': 'strongyloides', 'e_histolytica': 'entamoeba',
                 'g_lamblia': 'giardia', 'giardia_lamblia': 'giardia', 'h_nana': 'hymenolepis', 'neurocysticercosis': 'cysticercosis', 't_gondii': 'toxoplasma',
                 'isospora': 'cystoisospora', 'intestinal_parasites': 'any_pathogen', 'coinfection': 'mixed_infection', 'co_infection': 'mixed_infection', 'none': 'no_pathogen'}),
    'fungal': dict(prefix='YEI', groups={
        'fungus': ['candida', 'aspergillus', 'mucorales', 'cryptococcus', 'histoplasma', 'pneumocystis', 'dermatophytes', 'other_fungus'],
        'species': ['c_auris', 'c_albicans', 'c_tropicalis', 'c_parapsilosis', 'candida_other'], 'other': ['other_cause'], 'summary': ['any_pathogen', 'mixed_infection', 'no_pathogen']},
        aliases={'mucormycosis': 'mucorales', 'mucor': 'mucorales', 'rhizopus': 'mucorales', 'candida_auris': 'c_auris', 'candida_albicans': 'c_albicans', 'candida_tropicalis': 'c_tropicalis',
                 'candida_parapsilosis': 'c_parapsilosis', 'non_albicans_candida': 'candida_other', 'candida_glabrata': 'candida_other', 'c_glabrata': 'candida_other', 'nac': 'candida_other', 'pcp': 'pneumocystis', 'pjp': 'pneumocystis',
                 'cryptococcal': 'cryptococcus', 'aspergillosis': 'aspergillus', 'coinfection': 'mixed_infection', 'none': 'no_pathogen'}),
})
MODULES['tuberculosis'].update(parents={'resistance': 'tuberculosis'}, relabel=(('resistance', 'tuberculosis', 'bacterium'),))
MODULES['sepsis'].update(parents={'organism': 'any_pathogen'}, relabel=(('organism', 'any_pathogen', 'bacterium'),))
MODULES['urinary'].update(parents={'organism': 'any_pathogen'}, relabel=(('organism', 'any_pathogen', 'bacterium'),))
MODULES['fungal'].update(parents={'species': 'candida'}, relabel=(('species', 'candida', 'fungus'),))
IGNORE = {'denv_typed', 'monotypic', 'typed', 'total', 'tested', 'samples'}
OTHER_NAMES = {'other_virus', 'other_cause', 'other_arbovirus', 'p_other', 'other_or_unlisted', 'other_bacteria', 'rickettsia_other', 'other_parasite', 'other_fungus', 'candida_other', 'streptococcus'}
TYPED = {'serotype', 'species', 'subtype', 'organism', 'resistance'}
REASONS = {'case_report': 'case report or series under 10 patients', 'review': 'review, meta-analysis, burden estimate, guideline, editorial or protocol',
           'outside_india': 'setting outside India', 'not_human': 'animals, vectors, food, water or environment only',
           'no_acute_hepatitis_cohort': 'no acute hepatitis cohort (healthy people, donors, chronic liver disease, trials, surveys)',
           'no_patient_cohort': 'no patient cohort (healthy people, donors, serosurveys, trials, immunology, surveys)',
           'confirmed_cases_only': 'patients already diagnosed with one cause, no number tested', 'aes_cohort': 'encephalitis or meningitis cohort (encephalitis and meningitis module)',
           'isolates_only': 'isolates, strains or sequences with no number of patients tested', 'no_counts': 'no extractable counts with a denominator in the abstract',
           'diagnostic_accuracy': 'test evaluation without positivity among the patients', 'other': 'other',
           'no_cns_cohort': 'no encephalitis or meningitis cohort (healthy people, serosurveys, trials, other conditions)',
           'no_respiratory_cohort': 'no respiratory infection cohort (healthy people, serosurveys, trials, other conditions)',
           'covid_only': 'tested only for SARS-CoV-2 (outside this module)'}
CITY = {'raebareli': 'Uttar Pradesh', 'rae bareli': 'Uttar Pradesh', 'yavatmal': 'Maharashtra', 'ahilyanagar': 'Maharashtra', 'ahmednagar': 'Maharashtra',
        'sindri': 'Jharkhand', 'jorhat': 'Assam', 'dibrugarh': 'Assam', 'guwahati': 'Assam', 'silchar': 'Assam', 'tezpur': 'Assam', 'imphal': 'Manipur',
        'shillong': 'Meghalaya', 'aizawl': 'Mizoram', 'agartala': 'Tripura', 'kohima': 'Nagaland', 'dimapur': 'Nagaland', 'gangtok': 'Sikkim', 'itanagar': 'Arunachal Pradesh',
        'port blair': 'Andaman and Nicobar Islands', 'thiruvananthapuram': 'Kerala', 'trivandrum': 'Kerala', 'kochi': 'Kerala', 'cochin': 'Kerala',
        'kozhikode': 'Kerala', 'calicut': 'Kerala', 'thrissur': 'Kerala', 'alappuzha': 'Kerala', 'kottayam': 'Kerala', 'hyderabad': 'Telangana',
        'secunderabad': 'Telangana', 'warangal': 'Telangana', 'visakhapatnam': 'Andhra Pradesh', 'tirupati': 'Andhra Pradesh', 'vijayawada': 'Andhra Pradesh',
        'guntur': 'Andhra Pradesh', 'kurnool': 'Andhra Pradesh', 'rajahmundry': 'Andhra Pradesh', 'ahmedabad': 'Gujarat', 'surat': 'Gujarat', 'vadodara': 'Gujarat',
        'baroda': 'Gujarat', 'rajkot': 'Gujarat', 'jamnagar': 'Gujarat', 'bhopal': 'Madhya Pradesh', 'indore': 'Madhya Pradesh', 'jabalpur': 'Madhya Pradesh',
        'gwalior': 'Madhya Pradesh', 'raipur': 'Chhattisgarh', 'bilaspur': 'Chhattisgarh', 'bastar': 'Chhattisgarh', 'gurugram': 'Haryana', 'gurgaon': 'Haryana',
        'rohtak': 'Haryana', 'faridabad': 'Haryana', 'noida': 'Uttar Pradesh', 'ghaziabad': 'Uttar Pradesh', 'bareilly': 'Uttar Pradesh', 'jhansi': 'Uttar Pradesh',
        'puri': 'Odisha', 'koraput': 'Odisha', 'mangaluru': 'Karnataka', 'udupi': 'Karnataka', 'tumkur': 'Karnataka', 'shimoga': 'Karnataka', 'bellary': 'Karnataka',
        'goa': 'Goa', 'panaji': 'Goa', 'muzaffarpur': 'Bihar', 'gaya': 'Bihar', 'bhagalpur': 'Bihar', 'jammu': 'Jammu and Kashmir', 'leh': 'Ladakh',
        'solan': 'Himachal Pradesh', 'kangra': 'Himachal Pradesh', 'mandi': 'Himachal Pradesh', 'haridwar': 'Uttarakhand', 'nainital': 'Uttarakhand',
        'kolkata': 'West Bengal', 'kalyani': 'West Bengal', 'aiims new delhi': 'Delhi', 'solapur': 'Maharashtra', 'tiruvallur': 'Tamil Nadu', 'north arcot': 'Tamil Nadu', 'jawadhu': 'Tamil Nadu', 'khammam': 'Telangana', 'ymch': 'Karnataka'}
TEST_WORDS = re.compile(r'igm|igg|elisa|rna|dna|pcr|ns1|antigen|hbsag|culture|microscop|smear|rdt|rapid|isolation|serolog|neutrali|qbc|ict', re.I)


def region(t):
    t = (t or '').lower()
    if re.search(r'north[\s-]*east', t): return 'North East'
    if 'central' in t: return 'Central'
    if 'north' in t: return 'North'
    if 'south' in t: return 'South'
    if 'east' in t: return 'East'
    if 'west' in t: return 'West'
    if 'india' in t: return 'national or unstated'
    return ''


def split_outside(s, sep=';'):
    out, depth, cur = [], 0, ''
    for ch in s or '':
        if ch in '([': depth += 1
        elif ch in ')]': depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append(cur); cur = ''
        else:
            cur += ch
    out.append(cur)
    return [x.strip() for x in out if x.strip()]


def parse_res(res, size, known, aliases, typed=()):
    """Parse 'cause=pos/n (test: X, group: Y, note); ...' into result dicts. Returns (rows, problems)."""
    out, problems = [], []
    for chunk in split_outside(res):
        if '=' not in chunk:
            problems.append('no "=" in: ' + chunk); continue
        name, val = chunk.split('=', 1)
        val = val.replace('\u00b7', '.')
        lead = re.match(r'^\s*([^()\[\]]+?)\s*[\(\[]([^\)\]]*)[\)\]]\s*(?:,\s*(.*))?$', name)
        pre_notes = []
        if lead:
            name = lead.group(1); pre_notes = [x for x in (lead.group(2).strip(), (lead.group(3) or '').strip()) if x]
        brackets = re.findall(r'[\(\[]([^\)\]]*)[\)\]]', val)
        val = re.sub(r'[\(\[][^\)\]]*[\)\]]', '', val).strip()
        test = group = ''; notes = []
        for b in brackets:
            for item in b.split(','):
                item = item.strip()
                if not item: continue
                m = re.match(r'(test|group|year|period)\s*:\s*(.+)$', item, re.I)
                if m:
                    if m.group(1).lower() == 'test': test = m.group(2).strip()
                    else: group = m.group(2).strip()
                else:
                    notes.append(item)
        notes = pre_notes + notes
        if ',' in name:
            name, _, tail = name.partition(','); notes = [tail.strip()] + notes
        raw = name.strip()
        key = re.sub(r'[^a-z0-9_]', '', raw.lower().replace(' ', '_').replace('-', '_').replace('.', '_'))
        key = aliases.get(key, key)
        if key in IGNORE:
            problems.append('not a cause, left out: ' + chunk); continue
        if key not in known:
            notes.insert(0, raw); key = 'other_or_unlisted'
        note = ', '.join(notes)
        base = dict(pathogen=key, subgroup=group, test=test, note=note)
        m = re.match(r'^([\d.,]+)\s*/\s*([\d,]+)$', val)
        if m:
            pos, tst = num(m.group(1)), num(m.group(2))
            if pos is None or tst is None or tst == 0 or pos > tst:
                problems.append('impossible count: ' + chunk); continue
            out.append(dict(base, n_positive=int(round(pos)), n_tested=int(tst), pct=round(100 * pos / tst, 1), count_basis='reported count')); continue
        m = re.match(r'^([\d.]+)\s*%\s*(?:/\s*([\d,]+))?$', val)
        if m:
            p = num(m.group(1))
            if p is None or p > 100:
                problems.append('impossible %: ' + chunk); continue
            n = num(m.group(2)) if m.group(2) else (size if not group and key not in typed else None)
            if n:
                x = p / 100 * n; k = int(round(x))
                out.append(dict(base, n_positive=k, n_tested=int(n), pct=p, count_basis='derived from reported %' if abs(x - k) <= 0.3 else 'approximate: derived from a rounded %'))
            else:
                out.append(dict(base, n_positive=None, n_tested=None, pct=p, count_basis='percentage only'))
            continue
        m = re.match(r'^([\d,]+)$', val)
        if m and size and not group and key not in typed:
            pos = num(m.group(1)); pcts = [num(x) for x in re.findall(r'([\d.]+)\s*%', ' '.join(brackets))]
            if pos is not None and pos <= size and all(x is None or abs(100 * pos / size - x) <= 1 for x in pcts):
                out.append(dict(base, n_positive=int(pos), n_tested=int(size), pct=round(100 * pos / size, 1), count_basis='reported count (tested = group size)')); continue
        problems.append('unparsed value: ' + chunk)
    return out, problems


def reduce_tests(rows):
    """Keep one row per cause and subgroup: the overall count where given, else the largest single-test count."""
    by = defaultdict(list)
    for r in rows:
        k = (r['pathogen'], r['subgroup'].lower(), r['note'].lower() if r['pathogen'] in OTHER_NAMES else '')
        by[k].append(r)
    kept, issues = [], []
    for k, rs in by.items():
        if len(rs) == 1:
            kept.append(rs[0]); continue
        overall = [r for r in rs if not r['test']]
        tested = [r for r in rs if r['test']]
        if len(overall) == 1:
            r = dict(overall[0]); r['note'] = ', '.join(x for x in [r['note'], 'separate test counts also given: ' + ', '.join(t['test'] for t in tested)] if x)
            kept.append(r); continue
        if len(overall) > 1:
            plain = [r for r in overall if not r['note']]
            if len(plain) == 1:
                r = dict(plain[0]); r['note'] = 'breakdown also given: ' + '; '.join(x['note'] for x in overall if x['note'])
                kept.append(r); issues.append(f'{k[0]}: total kept, breakdown left out'); continue
            if all(re.search(r'\b(19|20)\d{2}\b', r['note']) for r in overall):
                for r in overall:
                    r = dict(r); r['subgroup'] = r['note']; r['note'] = ''; kept.append(r)
                issues.append(f'{k[0]}: results by year kept as subgroups'); continue
            best = max(overall, key=lambda r: (r['n_positive'] if r['n_positive'] is not None else -1, r['pct'] or 0))
            r = dict(best); r['note'] = ', '.join(x for x in [r['note'], 'largest of several results given for this cause; others: ' + '; '.join(x['note'] or '' for x in overall if x is not best)] if x)
            kept.append(r); issues.append(f'{k[0]}: largest of {len(overall)} results kept'); continue
        best = max(tested, key=lambda r: (r['n_positive'] if r['n_positive'] is not None else -1, r['pct'] or 0))
        r = dict(best); r['note'] = ', '.join(x for x in [r['note'], 'largest of separate test counts (' + ', '.join(t['test'] for t in tested) + '); combined count not given'] if x)
        kept.append(r)
    whole = {r['pathogen'] for r in kept if not r['subgroup'] and r['n_tested']}
    out = []
    for r in kept:
        if r['subgroup'] and r['n_tested'] and r['pathogen'] in whole and r['pathogen'] not in OTHER_NAMES:
            issues.append(f"{r['pathogen']}: subgroup count left out, whole-group count kept"); continue
        out.append(r)
    return out, issues


def as_list(v):
    v = (v or '').strip()
    if v.startswith('['):
        try: return [str(x) for x in json.loads(v)]
        except Exception: pass
        try: return [str(x) for x in ast.literal_eval(v)]
        except Exception: pass
    return [x for x in re.split(r'[;,]\s*', v) if x]


def main(argv):
    mod, rec_path, ans_path, out_dir = argv[:4]
    opt = {argv[i]: argv[i + 1] for i in range(4, len(argv) - 1, 2)}
    cfg = MODULES[mod]
    pg = {p: g for g, ps in cfg['groups'].items() for p in ps}
    known = set(pg)
    recs = json.load(open(rec_path))
    ans = {r['id']: r for r in csv.DictReader(open(ans_path))}
    dois = json.load(open(opt['--dois'])) if '--dois' in opt else {}
    dup = json.load(open(opt['--dup'])) if '--dup' in opt else {}
    ovr = json.load(open(opt['--ovr'])) if '--ovr' in opt else {}
    cross = {}
    for flag, label in (('--fever', 'fever'), ('--also', 'other module')):
        if flag in opt:
            for s in csv.DictReader(open(opt[flag])):
                cross.setdefault(s['pmid'], []).append(f"{label} table {s['study_id']}")
    studies, results, log, problems, inc_rows = [], [], [], [], []
    for pm in sorted(recs, key=lambda p: (recs[p].get('year') or '', p)):
        rec = recs[pm]; r = dict(ans.get(pm, {}))
        if pm in ovr and ovr[pm].get('res'): r['res'] = ovr[pm]['res']
        if pm in ovr and ovr[pm].get('exclude'):
            log.append(OrderedDict(OrderedDict(pmid=pm, first_author=rec.get('first_author', ''), year=rec.get('year', ''), title=rec.get('title', ''), doi=rec.get('doi', '')),
                                   decision='set aside', reason=ovr[pm]['exclude'], study_id='', reader_quote=r.get('quote') or '')); continue
        base = OrderedDict(pmid=pm, first_author=rec.get('first_author', ''), year=rec.get('year', ''), title=rec.get('title', ''), doi=rec.get('doi', ''))
        st, inc = r.get('status', ''), r.get('inc', '')
        if st == 'skipped' or (st and st not in ('ok', 'read')) or not inc:
            why = (r.get('why') or r.get('skipped') or st or 'unread')
            log.append(OrderedDict(base, decision='pending: screen by hand', reason=why, study_id='', reader_quote='')); continue
        if inc == 'N':
            log.append(OrderedDict(base, decision='set aside', reason=REASONS.get(r.get('why'), r.get('why') or 'other'), study_id='', reader_quote=r.get('quote') or '')); continue
        size = num(r.get('size') or '') if r.get('size') else None
        res, probs = parse_res(r.get('res'), size, known, cfg['aliases'], typed={p for p, g in pg.items() if g in TYPED})
        res, issues = reduce_tests(res)
        for p in probs + issues: problems.append(f'{pm}: {p}')
        if not res:
            log.append(OrderedDict(base, decision='set aside', reason='no extractable counts with a denominator in the abstract', study_id='', reader_quote=r.get('quote') or '')); continue
        if cfg.get('require') and not any(x['pathogen'] in cfg['require'][0] for x in res):
            log.append(OrderedDict(base, decision='set aside', reason=cfg['require'][1], study_id='', reader_quote=r.get('quote') or '')); continue
        inc_rows.append((pm, r, base, res, size, rec.get('journal', '')))
    for i, (pm, r, base, res, size, j) in enumerate(inc_rows, 1):
        sid = f"{cfg['prefix']}-{i:03d}"
        place = r.get('place') or ''
        state = find_state(place) or find_state(base['title'])
        if not state:
            low = (place + ' ' + base['title']).lower()
            for city, stt in CITY.items():
                if re.search(r'\b' + re.escape(city) + r'\b', low): state = stt; break
        ps, pe = period_split(r.get('period'))
        flags = as_list(r.get('flags')); tests = as_list(r.get('tests'))
        if r['inc'] == '?': flags.append('inclusion_to_confirm')
        doi = base['doi']
        if doi and dois.get(doi) is False: doi = ''
        notes = cross.get(pm, [])
        studies.append(OrderedDict(study_id=sid, first_author=base['first_author'], year=base['year'], doi=doi, pmid=pm, journal=j,
                                   state=state, zone=ZONE.get(state, '') or ('multiple states' if state == 'multiple' else region(place)), place=place,
                                   period_start=ps, period_end=pe, age_group=r.get('pop') or '', care=r.get('care') or '', n_tested=int(size) if size else '',
                                   tests_used='; '.join(tests), flags='; '.join(flags), source='abstract', duplicate_of=dup.get(pm, ''),
                                   overlap_note='; '.join('also in the ' + n for n in notes), screening_note=(ovr.get(pm) or {}).get('note', ''), reader_quote=r.get('quote') or ''))
        # serotype and species rows are shares of positives; where a reader gave the whole tested group, use the study's own positive count
        parents = cfg.get('parents', {'serotype': 'dengue', 'species': 'malaria', 'subtype': 'influenza'})
        for x in res:
            g = pg.get(x['pathogen'], 'other')
            if g in parents and x['n_tested']:
                pr = [y for y in res if y['pathogen'] == parents[g] and y['subgroup'] == x['subgroup'] and y['n_positive']]
                if pr and pr[0]['n_tested'] == x['n_tested'] and x['n_positive'] is not None and x['n_positive'] <= pr[0]['n_positive']:
                    x.update(n_tested=pr[0]['n_positive'], pct=round(100 * x['n_positive'] / pr[0]['n_positive'], 1), count_basis=x['count_basis'] + ' (denominator: the study\'s positive patients)')
        # a species or serotype count over the whole tested group, with no positive count to divide by, is positivity among all tested
        flags_now = as_list(r.get('flags'))
        for g0, par, grp in cfg.get('relabel', (('species', 'malaria', 'parasite'), ('serotype', 'dengue', 'virus'), ('subtype', 'influenza', 'virus'))):
            typed = [x for x in res if pg.get(x['pathogen']) == g0 and x['n_tested']]
            if not typed or any(y['pathogen'] == par for y in res) or 'preselected_subset' in flags_now: continue
            for x in typed:
                same = [y for y in typed if y['n_tested'] == x['n_tested'] and y['subgroup'] == x['subgroup']]
                if size and x['n_tested'] == int(size) and sum(y['n_positive'] or 0 for y in same) < x['n_tested']:
                    x['group_override'] = grp; x['note'] = ', '.join(v for v in ['positives among all patients tested', x['note']] if v)
        for x in res:
            g = x.get('group_override') or pg.get(x['pathogen'], 'other')
            note = x['note']
            if g in TYPED: note = ', '.join(t for t in ['share of positives typed', note] if t)
            results.append(OrderedDict(study_id=sid, pathogen=x['pathogen'], pathogen_group=g, subgroup=x['subgroup'], test=x['test'],
                                       n_positive=x['n_positive'] if x['n_positive'] is not None else '', n_tested=x['n_tested'] if x['n_tested'] is not None else '',
                                       pct=x['pct'], count_basis=x['count_basis'], note=note))
        log.append(OrderedDict(base, decision='included' + (' - to confirm' if r['inc'] == '?' else ''), reason='', study_id=sid, reader_quote=r.get('quote') or ''))
    sid_of = {s['pmid']: s['study_id'] for s in studies}
    for s in studies:
        if s['duplicate_of']: s['duplicate_of'] = sid_of.get(s['duplicate_of'], 'PMID ' + s['duplicate_of'])
    # possible overlaps: same state, overlapping years, a shared cause, and the same first author or place
    yrs = lambda s: (int(s['period_start'][:4]), int(s['period_end'][:4])) if s['period_start'] and s['period_end'] else None
    paths = defaultdict(set)
    for x in results: paths[x['study_id']].add(x['pathogen'])
    ov = defaultdict(list)
    for a in range(len(studies)):
        for b in range(a + 1, len(studies)):
            s, t = studies[a], studies[b]
            if not s['state'] or s['state'] != t['state'] or s['state'] == 'multiple': continue
            ys, yt = yrs(s), yrs(t)
            if not ys or not yt or ys[1] < yt[0] or yt[1] < ys[0]: continue
            if not (paths[s['study_id']] & paths[t['study_id']] - {'any_pathogen', 'mixed_infection', 'no_pathogen'}): continue
            if s['first_author'] == t['first_author'] or (s['place'] and s['place'].split(',')[0].strip().lower() == t['place'].split(',')[0].strip().lower()):
                ov[s['study_id']].append(t['study_id']); ov[t['study_id']].append(s['study_id'])
    for s in studies:
        if ov[s['study_id']]:
            s['overlap_note'] = '; '.join(x for x in [s['overlap_note'], 'possible overlap (same state, place or first author, overlapping years, shared cause): ' + ', '.join(ov[s['study_id']])] if x)

    def wcsv(name, rows):
        with open(os.path.join(out_dir, name), 'w', newline='', encoding='utf8') as fo:
            w = csv.DictWriter(fo, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    wcsv(f'{mod}_studies_{VER}.csv', studies)
    wcsv(f'{mod}_results_{VER}.csv', results)
    wcsv(f'{mod}_screening_log_{VER}.csv', log)
    pat = Counter(p for sid in paths for p in paths[sid])
    summ = dict(records=len(recs), studies=len(studies), result_rows=len(results), to_confirm=sum(1 for s in studies if 'inclusion_to_confirm' in s['flags']),
                duplicates=sum(1 for s in studies if s['duplicate_of']), overlap_flagged=sum(1 for s in studies if 'possible overlap' in s['overlap_note']),
                in_other_tables=sum(1 for s in studies if 'also in the' in s['overlap_note']),
                states=len(set(s['state'] for s in studies if s['state'] and s['state'] != 'multiple')), no_state=sum(1 for s in studies if not s['state']),
                decisions=Counter(l['decision'] for l in log).most_common(), reasons=Counter(l['reason'] for l in log if l['decision'] == 'set aside').most_common(),
                pathogen_studies=pat.most_common(), pct_only=sum(1 for x in results if x['count_basis'] == 'percentage only'),
                unlisted=[x['note'] for x in results if x['pathogen'] == 'other_or_unlisted'], problems=problems,
                pub_years=[min((s['year'] for s in studies), default=''), max((s['year'] for s in studies), default='')])
    json.dump(summ, open(os.path.join(out_dir, f'{mod}_summary.json'), 'w'), indent=1)
    return summ


if __name__ == '__main__':
    s = main(sys.argv[1:])
    print(json.dumps({k: v for k, v in s.items() if k not in ('problems', 'unlisted')}, indent=1)[:4000])
    print('problems:', len(s['problems']), '| unlisted names:', len(s['unlisted']))
