## The task

Screen and extract Indian studies on the causes of diarrhoea, for an open dataset. Each item is one PubMed record (title, journal, year, publication types, abstract).

inc=Y when ALL hold: (1) patients in India (a multi-country study counts only if India's numbers are given separately; then report India's numbers only); (2) stool or rectal-swab samples from a group of people with diarrhoea, gastroenteritis or dysentery (acute, persistent or bloody; hospital, outpatient, community or outbreak cases) were tested for one or more pathogens; (3) the abstract reports how many were positive for at least one pathogen, as a count or %, with a denominator. A study testing one pathogen counts when all diarrhoea patients in the group were tested for it (e.g. rotavirus EIA in 400 children with gastroenteritis). Rotavirus or other surveillance and genotyping studies count when they give how many samples were tested and how many were positive. Outbreaks, HIV-positive or malnourished patients, travellers, case-control studies (report the cases only) and season-limited cohorts are included, with flags.
inc=N with why = case_report (one patient or a series under 10) | review (review, meta-analysis, burden or modelling estimate, guideline, editorial, protocol) | outside_india | not_human (animals, food, water or environment only) | no_diarrhoea_cohort (healthy or asymptomatic people only, carriage studies, vaccine or treatment trials, immunology, risk-factor or practice surveys with no stool testing) | isolates_only (characterises isolates, strains or genotypes with no number of patients or samples tested) | no_counts (no extractable numbers) | diagnostic_accuracy (test evaluation with no positivity among the patients) | other.
inc=? when unsure (e.g. unclear whether the samples came from diarrhoea patients, or whether India's numbers are separate); still fill the fields.
For Y or ?: place = city or district and state as written ('multicentre: ...' if several); period = enrolment dates as 'YYYY-MM to YYYY-MM' or 'YYYY to YYYY' or '' if absent; pop and care as listed (under5 when every patient was under 5 years); size = diarrhoea patients or stool samples tested (number) or blank; tests = list of methods used, from culture, microscopy, antigen_test (EIA, ELISA, ICT, latex), pcr, multiplex_panel, sequencing, serology, unstated; res = semicolon list of pathogen=positives/tested, with tested = number tested for that pathogen if given, else the group size; write pathogen=x% when only a percentage is given. Give counts for the diarrhoea cases only, never for controls; when two tests give different counts for one pathogen, give the confirmatory one. Pathogen names: rotavirus, rotavirus_c, norovirus, adenovirus, astrovirus, sapovirus, enterovirus, other_virus, vibrio_cholerae, vibrio_other, shigella, salmonella, campylobacter, dec (diarrhoeagenic E. coli, all types together), etec, epec, eaec, stec, eiec, aeromonas, plesiomonas, c_difficile, etbf, other_bacteria, cryptosporidium, giardia, entamoeba, cyclospora, cystoisospora, microsporidia, blastocystis, helminths, other_parasite, any_pathogen (at least one found), mixed_infection, no_pathogen. flags = any of outbreak, hiv, malnutrition, persistent, bloody, travellers, season_restricted, single_pathogen, preselected_subset (only samples already positive or negative for something were tested), case_control, suspected_cases (enrolled as suspected cholera or another single disease), multicentre, community. Copy numbers exactly as written; never compute, convert or guess. For inc=N leave every other field empty.

## The fields

- "inc": one of "Y", "N", "?"
- "why": one of "case_report", "review", "outside_india", "not_human", "no_diarrhoea_cohort", "isolates_only", "no_counts", "diagnostic_accuracy", "other", ""
- "place": text
- "period": text
- "pop": one of "under5", "children", "adults", "all_ages", "unstated", ""
- "care": one of "inpatient", "outpatient", "mixed", "community", "unstated", ""
- "size": a number
- "tests": a list of texts
- "res": text
- "flags": a list of texts
- "quote": four to ten words in a row, copied from the item, on which the answer rests; null where it rests on something that the item leaves out
