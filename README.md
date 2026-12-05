# Infection Atlas

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Open data on infectious disease outbreaks and their causes — starting with India.**

> **India's first open, all-disease outbreak atlas built from IDSP weekly reports · MIT License**

Infection Atlas puts two kinds of evidence in one place, both coded by place and time:

1. **Outbreaks** – every outbreak a country's surveillance system publishes, one row per outbreak.
2. **Causes** – what published studies found when patients with a syndrome (fever, acute diarrhoea, …) were tested for pathogens.

Together they answer two questions for a district and a month: *what has broken out here before, and what was found when patients like these were tested?*

## India (first country)

| File (`countries/IN/data/`) | One row per | Rows |
|---|---|---|
| `idsp_outbreaks_v0.1.csv` | outbreak in the IDSP weekly reports, 2009 – 2026 | 28,755 |
| `idsp_report_index_v0.1.csv` | weekly report, with its link and checks | 897 |
| `fever_studies_v0.2.csv`, `fever_results_v0.2.csv` | fever study cohort / pathogen result | 189 cohorts |
| `diarrhoea_studies_v0.1.csv`, `diarrhoea_results_v0.1.csv` | acute diarrhoea study cohort / pathogen result | 364 cohorts, 645 results |
| `*_screening_log_*.csv` | PubMed record screened, with the decision | |

Checks: in the 422 weekly reports that state their own outbreak count, the parsed count matches exactly in 90% and is within 2 in 99%. Methods, checks and limits: `docs/Infection Atlas India v0.1 Methods and Data Dictionary.docx`.

## Weekly update

`.github/workflows/weekly-update.yml` runs every Tuesday (and on demand). It reads the National Centre for Disease Control's weekly outbreaks page, downloads new reports, reads their tables (`countries/IN/pipeline/`), rebuilds the outbreak table and the website data, and commits only when something changed.

## Website

`site/` is a static site (Leaflet map). `tools/build_site_data.py` turns the CSVs into the JSON the site reads. Deploy on Vercel with the root directory set to `site`.

## Layout

```
countries/IN/data        India data (CSV)
countries/IN/pipeline    IDSP/NCDC download, PDF reading, table building
countries/IN/literature  screening rules and build scripts for the study modules
global/                  worldwide layer (planned)
site/                    website
tools/                   site data builder
templates/               blank study and result templates for contributors
docs/                    methods and data dictionary
```

## Cite

Jaideep Rao M. *Infection Atlas*, version 0.1. 2026. MIT License. https://github.com/jaideeprao22/infection-atlas (see `CITATION.cff`).

## MIT License and sources

Code, table structure and documents: MIT License, © 2026 Jaideep Rao M. Outbreak investigation notes are quoted from the Integrated Disease Surveillance Programme reports of the Ministry of Health and Family Welfare, Government of India; every row links to its report. Study results are facts reported in the cited papers; every row carries its DOI or PubMed ID.
