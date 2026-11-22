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
uploads skip already mapped `(source_system, source_patient_id)` identities
without duplicating clinical records. The response includes the generated
source UUIDs and field-level validation issues. Error messages omit patient
field values.

Vital-sign values are persisted in the `vital_signs` table and converted to
FHIR R4 `Observation` resources when exporting a patient. Missing or partial
measurements remain optional; malformed blood-pressure text is reported as a
validation warning without discarding other measurements.

Apply the Alembic migrations with `alembic upgrade head`. The source-identity
uniqueness migration stops with an explicit error if duplicate source mappings
already exist; resolve those mappings before retrying the migration. The
following migration permits unknown patient birth dates, which are required by
some Hospital A records.
