# Backend data ingestion

The backend accepts multipart uploads at `POST /api/v1/ingestion/` with:

- `file`: Hospital A CSV or Hospital B JSON.
- `source_system`: exactly `Hospital A` or `Hospital B`.

Uploads are limited to 5 MB. Backend XLSX ingestion is not supported; it returns
HTTP 415. Browser-side previews and exports may still parse XLSX, but they do
not persist data.

Hospital A's CSV has one row per patient encounter. Rows are grouped only by
their explicit `Patient_ID`; conflicting first name, last name, DOB, or gender
values reject that source identity. Hospital B uses the existing JSON shape
with `MRN`, `patient`, and the supported clinical resource arrays. No
demographic matching is used to link patients across hospitals.

Each accepted hospital identity gets a new `ConcordPatient`, a `PatientSource`
mapping, and its supported clinical records in one SQL transaction. Repeated
uploads of an already mapped `(source_system, source_patient_id)` are rejected.
The response includes the generated source UUIDs and field-level validation
issues. Error messages omit patient field values.

Vital-sign values are persisted as typed `Observation` entries rather than a
new table. Blood pressure is stored as separate systolic and diastolic
observations; malformed values are reported as validation warnings. Existing
observation columns preserve the numeric value, measurement date, and available
units without a schema change.

Before deploying, apply the Alembic migration
`5c42f2a0a901_unique_patient_source_identity`. It adds a non-destructive
uniqueness constraint and stops with an explicit error if duplicate source
mappings already exist; resolve those mappings before retrying the migration.
