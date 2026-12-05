// Infection Atlas. MIT License, Copyright (c) 2026 Jaideep Rao M.
// Interface text. Add a language by adding a block with the same keys.
window.I18N = {
  en: {
    'tag': "India's First All-Disease Infection Atlas with an MIT License", 'nav-map': 'Globe', 'nav-causes': 'What causes it', 'nav-about': 'About & data',
    'howto': 'How to use', 'howto2': 'How to use',
    'howto-map': "Choose a disease group, a disease and the years. Circles show how many outbreaks each state reported to India's Integrated Disease Surveillance Programme. Tap a circle to list that state's outbreaks, each with a link to the government report it came from.",
    'howto-causes': 'Pick a syndrome and a state. The table shows, for each pathogen, how many Indian studies tested for it and what share of patients tested positive, pooled across studies. Repeat publications of the same data are counted once. Read the studies before using a number for a decision.',
    'group': 'Disease group', 'disease': 'Disease', 'from': 'From', 'to': 'To', 'peryear': 'Outbreaks per year',
    'countries': 'Countries with data: India. More countries are being added; see About & data to contribute.',
    'syndrome': 'Syndrome', 'state': 'State', 'studies': 'Studies', 'about-h': 'About Infection Atlas',
    all: 'All', allIndia: 'All India', outbreaks: 'outbreaks', cases: 'cases', deaths: 'deaths', report: 'report', started: 'started',
    tapCircle: 'Tap a circle on the map to list outbreaks.', showing: 'Showing the latest', of: 'of',
    pathogen: 'Pathogen', nStudies: 'Studies', pooled: 'Positive / tested (pooled)', pct: 'Pooled %', range: 'Range across studies',
    study: 'Study', place: 'Place', period: 'Period', n: 'Tested', confirm: 'to confirm', repeats: 'repeats',
    fever: 'Fever', diarrhoea: 'Acute diarrhoea', summary: (s, c) => `${s} studies (${c} marked to confirm).`, foundPos: 'found positive in note'
  }
};
