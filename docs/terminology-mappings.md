# Terminology mapping examples

## Scope

CONCORD's terminology catalog and generated CSV files are project reference data
used by the synthetic dataset. They are not a terminology service or a general
free-text coding engine. In particular, the FHIR transformers do not look up a
code by description, verify that a supplied code belongs to a terminology
system, or translate one system's code into another.

The examples below distinguish a **reference-table match** from what the
current ingestion and FHIR code actually does. The sample clinical data is
synthetic and must not be used for clinical decision-making.

## Successful reference-table examples

| Input concept | Catalog/reference entries | Current pipeline behavior |
| --- | --- | --- |
| Type 2 Diabetes Mellitus | The condition catalog pairs ICD-10-CM `E11.9` with SNOMED CT `44054006`. Both are listed in the ICD-10 and SNOMED CSVs. | Hospital B normalization carries its supplied `icd10` value into the common condition `code`. The Condition transformer preserves that code and the description; it does **not** translate ICD-10 to SNOMED CT and does not add a coding `system`. |
| Hemoglobin | The LOINC reference row is `718-7`, Hemoglobin, with UCUM unit `g/dL`. | When this code is supplied on a common observation, the Observation transformer emits it with `system: "http://loinc.org"` and preserves the test name as display text. |
| Metformin | The RxNorm reference row is `860975`, Metformin, with typical dose `500 mg`, route `Oral`, and frequency `BID`. | When supplied on a common medication, the MedicationRequest transformer preserves the code and medication name. It currently does not add a coding `system`. |

These are supported catalog examples, not evidence that the runtime automatically
maps an arbitrary source description to one of these codes. The LOINC reference
table and its provenance are described in [data/README.md](../data/README.md).

## Unsuccessful or unmapped examples

| Input | Why it is not a successful mapping | Current behavior and safe interpretation |
| --- | --- | --- |
| Condition code `HOSP-A-DM2` with description `Type 2 diabetes` | This illustrative hospital-local identifier is not an entry in the project ICD-10 or SNOMED reference tables. A similar description is not enough to establish code equivalence. | The Condition transformer preserves a supplied code and description but does not validate or translate them. Treat this as unmapped and request a source-specific crosswalk; do not infer `E11.9` or `44054006` from the text alone. |
| Description `diabetes` with no code | The description is ambiguous and no runtime text-matching resolver is implemented. | The Condition transformer emits descriptive text without a coding when no code is supplied. Keep it unmapped until an authorized reviewer or source crosswalk identifies the intended concept. |
| Observation code `HOSP-A-HB` with test `Hemoglobin` | This illustrative local code is not the LOINC code `718-7`. | The Observation transformer preserves this code without a system URI because it is absent from the project's LOINC reference table. It remains unmapped; a similar display name is not evidence of equivalence. |
| Medication code `HOSP-A-MET` with name `Metformin` | This illustrative local identifier is not established as RxNorm `860975` by the reference table. | The MedicationRequest transformer passes the code through without a system URI or validation. Do not treat the matching display name as proof of RxNorm equivalence. |

Lab observation codes are assigned the LOINC system URI only when the code is
present in the project's maintained LOINC reference table. An unrecognized code
is preserved in a FHIR `coding` element without a `system`; it is not translated
or treated as a verified mapping. Resource generation is not equivalent to
terminology validation. Obtain a verified source crosswalk before assigning a
standard terminology system to an unmapped code.

## Where to verify the examples

- The curated concept tuples and label variants are in
  [data/scripts/terminology_catalog.py](../data/scripts/terminology_catalog.py).
- Generated reference tables are in
  [data/terminology/](../data/terminology/); regenerate them with
  `python data/scripts/build_terminology.py`.
- Hospital B's field-to-common-schema normalization is in
  [backend/app/services/data_ingestion.py](../backend/app/services/data_ingestion.py).
- FHIR code preservation and system assignment are in
  [fhir/condition_transformer.py](../fhir/condition_transformer.py),
  [fhir/observation_transformer.py](../fhir/observation_transformer.py), and
  [fhir/medication_transformer.py](../fhir/medication_transformer.py).
- Representative output behavior is covered by
  [tests/test_fhir_condition.py](../tests/test_fhir_condition.py),
  [tests/test_fhir_observation.py](../tests/test_fhir_observation.py),
  [tests/test_fhir_medication.py](../tests/test_fhir_medication.py), and
  [tests/test_data_integration_edge_cases.py](../tests/test_data_integration_edge_cases.py).
