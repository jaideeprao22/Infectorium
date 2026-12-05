// Infectorium. MIT License, Copyright (c) 2026 Dr. Jaideep Rao M.
// Interface text. Add a language by adding a block with the same keys.
window.I18N = {
  en: {
    'tag': "India's First All-Disease Infection Atlas with an MIT License", 'nav-map': 'Globe', 'nav-causes': 'What causes it', 'nav-about': 'About & data',
    'howto': 'How to use', 'howto2': 'How to use',
    'howto-map': "Choose a disease group, a disease and the years. Circles show how many outbreaks each state reported to India's Integrated Disease Surveillance Programme. Tap a circle to list that state's outbreaks, each with a link to the government report it came from.",
    'howto-causes': "Pick a disease group and a state. The first table covers every disease in India's IDSP outbreak reports: outbreaks, cases, deaths, and the pathogens the investigation notes recorded as found positive. For fever, acute diarrhoea, acute hepatitis, vector-borne fevers, encephalitis and meningitis, zoonotic infections, vaccine-preventable and rash illnesses, respiratory infections and enteric fever, and for tuberculosis, sepsis, urinary tract infection, sexually transmitted infections, parasitic and fungal infections, a table shows what published Indian studies found when patients were tested, pooled across studies, with repeat publications counted once. Dengue serotypes, malaria species, influenza subtypes, Candida species, organisms in blood and urine cultures and drug resistance are shown as a share of the positives typed when the study reports them that way. Read the reports and studies before using a number for a decision.",
    'group': 'Disease group', 'disease': 'Disease', 'from': 'From', 'to': 'To', 'peryear': 'Outbreaks per year',
    'countries': 'Countries with data: India. More countries are being added; see About & data to contribute.',
    'syndrome': 'Disease group', 'state': 'State', 'studies': 'Studies', 'about-h': 'About Infectorium',
    all: 'All', allIndia: 'All India', outbreaks: 'outbreaks', cases: 'cases', deaths: 'deaths', report: 'report', started: 'started',
    tapCircle: 'Tap a circle on the map to list outbreaks.', showing: 'Showing the latest', of: 'of',
    pathogen: 'Pathogen', nStudies: 'Studies', pooled: 'Positive / tested (pooled)', pct: 'Pooled %', range: 'Range across studies',
    study: 'Study', place: 'Place', period: 'Period', n: 'Tested', confirm: 'to confirm', repeats: 'repeats',
    fever: 'Fever', diarrhoea: 'Acute diarrhoea', allDiseases: 'All diseases', named: 'What the outbreak reports named', tested: 'What studies found when patients were tested', typed: 'share of positives typed', allTested: 'among all patients tested', disease: 'Disease', nOutbreaks: 'Outbreaks', nCases: 'Cases', nDeaths: 'Deaths', posNotes: 'Found positive in investigation notes (outbreaks)', obsum: (o, d) => `${o} outbreaks across ${d} ${d === 1 ? 'disease' : 'diseases'}, from IDSP weekly reports since 2009.`, summary: (s, c) => `${s} studies (${c} marked to confirm).`, foundPos: 'found positive in note'
  }
};
