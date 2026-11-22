# FHIR validation and HAPI read-back

## Resource-type support

`fhir/validator.py::validate_fhir_resource` performs basic structural checks
for the resource types below. This is a project-specific allowlist, not full
FHIR R4 profile validation.

| Resource type | Minimum checks performed |
| --- | --- |
| `Patient` | `id`, `name` |
| `Encounter` | `id`, `status`, `subject` |
| `Condition` | `id`, `subject`, `code` |
| `Observation` | `id`, `status`, `subject`, `code` |
| `MedicationRequest` | `id`, `status`, `intent`, `subject`, `medicationCodeableConcept` |
| `Procedure` | `id`, `status`, `subject`, `code` |
| `AllergyIntolerance` | `id`, `patient`, `code` |
| `Bundle` | `id`, `type`, `entry` |

Any other `resourceType` is rejected with
`Unsupported FHIR resource type: {resource_type}`. For example, the current
validator does not support `DiagnosticReport`, `CarePlan`, `Immunization`,
`Device`, or `DocumentReference`. Other types not listed in the table are also
unsupported. `validate_fhir_bundle` applies the same checks to each entry and
prefixes resource errors with the entry index.

The current transformers create Patient, Encounter, Condition, Observation,
MedicationRequest, Procedure, and AllergyIntolerance resources. There are no
CONCORD converters or read-back helpers for the unsupported examples above.
Do not treat passing this validator as proof that a resource meets every FHIR
R4 requirement or a deployment-specific profile.

## Patient read-back

`fhir/hapi_client.py::get_patient(patient_id)` performs an HTTP GET against
`{HAPI_FHIR_BASE_URL}/Patient/{patient_id}`, raises for unsuccessful HTTP
responses, and returns the decoded JSON. `HAPI_FHIR_BASE_URL` defaults to
`http://localhost:8080/fhir`.

The live round-trip test is
`tests/test_hapi_patient.py::test_create_and_get_patient_in_hapi`. It creates
a Patient, reads it back using the ID returned by HAPI, and checks the ID and
selected name fields. It is marked `integration`. The test fixture first
probes the server's `/metadata` endpoint; if HAPI is unavailable, pytest skips
the test unless `HAPI_REQUIRED` is set to `1`, `true`, or `yes`.

To require a live HAPI run rather than accepting a skip, start the configured
HAPI server and run:

```powershell
$env:HAPI_REQUIRED = "1"
python -m pytest -m integration tests/test_hapi_patient.py
```

The automated offline tests cover the read client's request/response handling
and rejection of unsupported resource types:

```powershell
python -m pytest tests/test_hapi_client.py tests/test_fhir_validator.py tests/test_fhir_bundle_validator.py
```

Only Patient read-back is currently implemented. Creating other resource types
does not imply that generic retrieval or read-back is available for them.
