# CONCORD — dataset

Synthetic-only data. No real patient/PHI data used.

## Structure
```
data/
  raw/                      (reserved for pre-synthesis source drops; empty for a synthetic-only project)
  synthetic/
    master_patients.csv     600 master synthetic identities (ground-truth generator, NOT for AI runtime)
    hospital_a.csv          480 patients, flat/legacy CSV, 916 encounter rows
    hospital_b.json         480 patients, nested JSON, encounter-linked arrays
  processed/
    normalized_records.csv  common-schema version for AI + backend consumption (1832 rows)
  terminology/
    snomed/ loinc/ icd10/ rxnorm/ ucum/   reference code tables used to build + will drive FHIR mapping

ground_truth/
  ground_truth.csv          hospital_a_id, hospital_b_id, ground_truth, case_type
                             NEVER feed this into the runtime AI matching workflow — eval/testing only

scripts/
  terminology_catalog.py    shared clinical concept catalog (conditions/meds/labs/procedures/allergies)
  build_terminology.py      writes terminology/*.csv
  generate_dataset.py       generates master identities + both hospital datasets + ground truth
  normalize.py              builds data/processed/normalized_records.csv
  validate_dataset.py       checks output against the Definition of Done
```

## Regenerating
```
cd scripts
python3 build_terminology.py
python3 generate_dataset.py
python3 normalize.py
python3 validate_dataset.py
```
Seeded with `random.seed(42)` / `Faker.seed(42)` — reruns are reproducible until the generator logic changes.

## LOINC terminology and reference ranges
LOINC codes in `terminology/loinc/loinc_codes.csv` were checked against the official
[LOINC code pages](https://loinc.org/). The table uses concise, project-facing lab
labels; consult the official record for the full LOINC name and definition. LOINC use
is subject to the current [LOINC License](https://loinc.org/license/).

Reference ranges in the synthetic table are illustrative examples only. They are not
clinical guidance or suitable for interpreting real results; actual ranges vary by
laboratory, assay, age, sex, pregnancy status, and clinical context.

See [the terminology mapping examples](../docs/terminology-mappings.md) for examples
of catalog matches and unmapped source codes, including current FHIR pass-through
behavior and its limitations.

## Definition of Done — status
All 15 automated checks pass (see validate_dataset.py output): 600 master identities,
480/480 hospital split, 360 shared (120 Easy / 108 Moderate / 72 Difficult / 60 Ambiguous),
36 hard negatives, valid CSV/JSON schemas, ground truth kept separate from runtime data.

## Still needs team sign-off before freezing (per spec §10, §13)
- [ ] Share with Karunya for AI-suitability review
- [ ] Share with backend/ingestion owner for compatibility review
- [ ] All three members approve → freeze as Dataset v1
- [ ] Any later changes must be versioned (v1.1, v2...), not silently edited
