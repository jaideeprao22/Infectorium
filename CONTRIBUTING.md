# Contributing to Infection Atlas

## Add a study
1. Use the blank files in `templates/`: one row in `study_template.csv` for the study cohort, and one row per pathogen in `result_template.csv`, joined by `study_id`.
2. Copy numbers exactly as the paper gives them: `n_positive` and `n_tested` for each pathogen, among patients with the syndrome (cases only in case-control studies).
3. Give the DOI or PubMed ID, the state and place, the enrolment period, the age group (`under5`, `children`, `adults`, `all_ages`, `unstated`) and the tests used.
4. Open a pull request, or open an issue with the "Add a study" template if you prefer.

The screening rules used so far are in `countries/IN/literature/screen_task.md`.

## Correct an outbreak row
Open an issue with the "Wrong outbreak row" template, giving the outbreak ID and the page of the linked report.

## Add a country
Create `countries/<ISO2>/` with `data/`, `pipeline/` and a README naming the source, its terms of use, and how often it updates. Keep the same column names as the India tables and add `country_iso3`.

## MIT License

Infection Atlas is released under the MIT License (see `LICENSE`). Anything you contribute is released under the same MIT License.
