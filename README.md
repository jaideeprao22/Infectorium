# Infectorium

*First released 5 December 2026.*

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24855381.svg)](https://doi.org/10.5281/zenodo.24855381)

**Open data on infectious disease outbreaks and their causes — starting with India.**

> **India's First All-Disease Infection Atlas with an MIT License**
>
> Built from India's IDSP weekly outbreak reports, 2009 to today.

**Live globe: https://infectorium.jaideeprao.com**

A 3D globe in the browser: every outbreak India's surveillance programme has reported since 2009, one dot each at district level, with a time-lapse from 2009 to today, WHO outbreak news worldwide read live, NASA satellite rain and land-heat layers, weather on tap, and a "near me" summary of what has broken out within 75 km. No sign-up, no API key.

Infectorium puts two kinds of evidence in one place, both coded by place and time:

1. **Outbreaks** – every outbreak a country's surveillance system publishes, one row per outbreak.
2. **Causes** – what published studies found when patients with a syndrome (fever, acute diarrhoea, acute hepatitis, suspected dengue, chikungunya, Zika or malaria, encephalitis and meningitis, zoonotic infections, vaccine-preventable and rash illnesses, respiratory infections, enteric fever, tuberculosis, sepsis, urinary tract infection, sexually transmitted infections, parasitic and fungal infections) were tested for pathogens.

Together they answer two questions for a district and a month: *what has broken out here before, and what was found when patients like these were tested?*

## India (first country)

| File (`countries/IN/data/`) | One row per | Rows |
|---|---|---|
| `idsp_outbreaks_v0.1.csv` | outbreak in the IDSP weekly reports, 2009 – 2026 | 28,755 |
| `idsp_report_index_v0.1.csv` | weekly report, with its link and checks | 897 |
| `district_points_v0.1.csv` | district name as written, with where it is drawn on the globe and how it was placed | 2,493 |
| `fever_studies_v0.2.csv`, `fever_results_v0.2.csv` | fever study cohort / pathogen result | 189 cohorts |
| `diarrhoea_studies_v0.1.csv`, `diarrhoea_results_v0.1.csv` | acute diarrhoea study cohort / pathogen result | 364 cohorts, 645 results |
| `hepatitis_studies_v0.1.csv`, `hepatitis_results_v0.1.csv` | acute hepatitis study cohort / cause result | 165 cohorts, 377 results |
| `vectorborne_studies_v0.1.csv`, `vectorborne_results_v0.1.csv` | vector-borne fever study cohort / cause result (dengue serotypes and malaria species as shares of positives typed) | 493 cohorts, 1,096 results |
| `encephalitis_studies_v0.1.csv`, `encephalitis_results_v0.1.csv` | acute encephalitis and meningitis study cohort / cause result | 269 cohorts, 612 results |
| `zoonotic_studies_v0.1.csv`, `zoonotic_results_v0.1.csv` | zoonotic infection study cohort / cause result (leptospirosis, scrub typhus and other rickettsioses, brucellosis, Q fever, KFD, CCHF, anthrax, rabies) | 301 cohorts, 551 results |
| `vaccinepreventable_studies_v0.1.csv`, `vaccinepreventable_results_v0.1.csv` | vaccine-preventable and rash illness study cohort / cause result (measles, rubella, mumps, chickenpox, diphtheria, pertussis) | 69 cohorts, 92 results |
| `respiratory_studies_v0.1.csv`, `respiratory_results_v0.1.csv` | respiratory infection study cohort / cause result (influenza types and subtypes as shares of positives typed) | 298 cohorts, 919 results |
| `entericfever_studies_v0.1.csv`, `entericfever_results_v0.1.csv` | enteric fever study cohort / cause result | 94 cohorts, 256 results |
| `tuberculosis_studies_v0.1.csv`, `tuberculosis_results_v0.1.csv` | tuberculosis case detection study cohort / result (rifampicin resistance as a share of positives tested) | 464 cohorts, 666 results |
| `sepsis_studies_v0.1.csv`, `sepsis_results_v0.1.csv` | sepsis and bloodstream infection study cohort / result (organisms as shares of positive cultures where reported so) | 298 cohorts, 742 results |
| `urinary_studies_v0.1.csv`, `urinary_results_v0.1.csv` | urinary tract infection study cohort / result | 169 cohorts, 477 results |
| `sti_studies_v0.1.csv`, `sti_results_v0.1.csv` | sexually transmitted and reproductive tract infection study cohort / result | 426 cohorts, 1,050 results |
| `parasitic_studies_v0.1.csv`, `parasitic_results_v0.1.csv` | parasitic infection study cohort / result (kala-azar, filariasis, intestinal parasites, toxoplasmosis, cysticercosis) | 408 cohorts, 878 results |
| `fungal_studies_v0.1.csv`, `fungal_results_v0.1.csv` | fungal infection study cohort / result (read by Claude Haiku) | 322 cohorts, 521 results |
| `*_screening_log_*.csv` | PubMed record screened, with the decision | |

Checks: in the 422 weekly reports that state their own outbreak count, the parsed count matches exactly in 90% and is within 2 in 99%. Methods, checks and limits: `docs/Infectorium India v0.1 Methods and Data Dictionary.docx`.

## Outbreak update

`.github/workflows/weekly-update.yml` runs every Tuesday, Thursday and Saturday (and on demand). It reads the National Centre for Disease Control's weekly outbreaks page, downloads new reports, reads their tables (`countries/IN/pipeline/`), rebuilds the outbreak table and the website data, and commits only when something changed.

## Website

`site/` is a static site (3D globe). `tools/build_site_data.py` turns the CSVs into the JSON the site reads. Deploy on Vercel with the root directory set to `site`.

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

Dr. Jaideep Rao M. *Infectorium*, version 1.0.0. Zenodo; 2026. MIT License. https://doi.org/10.5281/zenodo.24855381 (see `CITATION.cff`).

## The globe

- Engine: [CesiumJS](https://cesium.com/cesiumjs/) (Apache 2.0), the engine behind God's Eye View.
- Imagery: NASA GIBS (Black Marble night lights, Blue Marble, IMERG rain, MODIS land surface temperature).
- World outbreak news: World Health Organization Disease Outbreak News, read live by the browser.
- Weather on tap: Open-Meteo.
- Photoreal 3D cities: Google Photorealistic 3D Tiles through Cesium ion (key in `site/config.js`).
- Spread pulses: a ring grows from each outbreak in the week it is reported, as the time-lapse plays.
- View modes: night vision, thermal and surveillance.
- Districts to watch: districts ranked by vector-borne and water-borne outbreaks in the coming two months of past years, weighted by rain over the last and next 14 days, river flow forecast against the past year's median (GloFAS, Open-Meteo) and days of 40°C or more.
- Floods and cyclones: GDACS events in India over the past year, read live; each card counts the IDSP outbreaks reported within 200 km in the 8 weeks after.
- District briefings: the highest-yield tests for that district's outbreaks, pooled from the study tables (state studies when enough exist, otherwise all-India).
- Live ticker: the latest WHO Disease Outbreak News.
- Outbreak forecast: chance of at least one IDSP outbreak report in each district over the next 4 weeks, from a logistic model on past seasons and recent reports that allows for the reporting delay (`tools/build_forecast.py`, run by the weekly update). Tested on 2022 onward: AUC 0.76, against 0.70 for past seasons alone.
- Animal and bird outbreaks: WOAH WAHIS events in India and neighbouring countries, read live.
- Nearest hospitals: OpenStreetMap through Overpass, in every place card; bloodstream and urine culture results from the study tables.
- Ask the atlas: a question such as "dengue in Telangana 2023 monsoon" sets the filters, the time window and the camera.
- Stories: guided tours of past outbreaks (Nipah, Japanese encephalitis, Zika, Kyasanur forest disease, cholera, scrub typhus) built from the table.
- Trip check: outbreaks reported in chosen states in the travel month in past years, with a link to CDC travel advice.
- District dots: placed at the district town with the GeoNames town list (CC BY 4.0) by `tools/place_districts.py`; a name that could not be placed is drawn at the state centre. Country centres: Natural Earth (public domain). This project draws no boundaries.

## MIT License and sources

Code, table structure and documents: MIT License, © 2026 Dr. Jaideep Rao M. Outbreak investigation notes are quoted from the Integrated Disease Surveillance Programme reports of the Ministry of Health and Family Welfare, Government of India; every row links to its report. Study results are facts reported in the cited papers; every row carries its DOI or PubMed ID.
