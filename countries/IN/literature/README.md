# India study modules – how they were built

- `screen_task.md`: the screening and extraction rules every PubMed record was read against (acute diarrhoea module).
- `build_diarr.py`: turns the reading answers into the study, result and screening-log tables (acute diarrhoea).
- `apply_pctfix.py`: applies the second reading of results that were derived from percentages (acute diarrhoea).
- `hepatitis_screen_task.md`, `vectorborne_screen_task.md`: the screening and extraction rules for the acute hepatitis and vector-borne fever modules.
- `build_module.py`: turns the reading answers of the acute hepatitis or vector-borne fever module into its study, result and screening-log tables. It applies the hand corrections in `module_corrections.json` (results set from the abstract, and papers that repeat another included cohort).
- `india_places.py`: state names, zones and aliases used to place studies.

The diarrhoea scripts document the method; they ran in the original workspace and are kept as a record. `build_module.py` runs from this folder given the PubMed records and the reading answers. Details: `docs/Infectorium India v0.1 Methods and Data Dictionary.docx`.

---
Released under the MIT License (see `LICENSE` at the top of the repository).
