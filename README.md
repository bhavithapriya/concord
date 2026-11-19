# Concord

Concord is a synthetic-data healthcare integration project with patient identity
resolution, normalized clinical records, a FastAPI backend, and FHIR R4
transformers. The datasets in `data/synthetic/` are synthetic; do not use this
development setup with real patient information.

## Requirements

- Python 3.11 or newer
- Docker Desktop with Docker Compose v2.20 or newer (for PostgreSQL and HAPI FHIR)
- Node.js 20 or newer (optional, for the frontend)

Python dependencies are listed in `requirements.txt`. Frontend dependencies and
versions are defined in `frontend/package-lock.json`.

## Install

From the repository root in PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Database and HAPI FHIR

The Compose file starts PostgreSQL for Concord and a pinned HAPI FHIR R4 server.
HAPI's development configuration uses its default local storage. The published
HAPI image is bound to localhost and is intended for integration testing only;
it has no production security configuration.

```powershell
$dbPassword = [guid]::NewGuid().ToString("N")
$env:POSTGRES_PASSWORD = $dbPassword
docker compose up -d --wait postgres hapi
$env:DATABASE_URL = "postgresql+psycopg://concord:$dbPassword@localhost:5432/concord"
$env:HAPI_FHIR_BASE_URL = "http://localhost:8080/fhir"
```

Wait for HAPI to finish starting before running integration tests:

```powershell
$hapiReady = $false
for ($attempt = 0; $attempt -lt 60 -and -not $hapiReady; $attempt++) {
    try {
        Invoke-RestMethod "$env:HAPI_FHIR_BASE_URL/metadata" -TimeoutSec 2 | Out-Null
        $hapiReady = $true
    } catch {
        Start-Sleep -Seconds 2
    }
}
if (-not $hapiReady) { throw "HAPI FHIR did not become ready" }
```

Run the database migrations:

```powershell
alembic upgrade head
```

To stop the services:

```powershell
docker compose down
```

To also delete the local PostgreSQL data volume, use `docker compose down -v`.
The generated PostgreSQL password is kept in the current PowerShell session.
Use a secure password and a protected secrets store for any shared environment.

## Run the API

With `DATABASE_URL` set and migrations applied:

```powershell
uvicorn backend.app.main:app --reload
```

The API health route is `/api/v1/health`; interactive API documentation is at
`/docs`.

## Data ingestion and tests

With the API running, ingest the bundled source datasets:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/api/v1/ingestion/hospital-a
Invoke-RestMethod -Method Post http://localhost:8000/api/v1/ingestion/hospital-b
```

Each response includes the generated `source_record_id`, its current
`concord_patient_id`, source system, and source patient ID. Imports are
idempotent: importing the same source system and source patient ID again returns
the existing mapping and does not duplicate clinical records.
Missing Hospital A birth dates are preserved as unknown, not replaced with
invented values.

To compare records, submit their source record IDs to
`POST /api/v1/matching/run`. The matching result is a candidate only. Submit the
human decision to
`POST /api/v1/reviews/{match_result_id}/decision`. Only an approved `MATCH`
links the source records to the first source's Concord patient and moves the
other source's clinical records to that canonical patient. `NO_MATCH` and
`REVIEW` keep their identities separate.

Run the offline unit and integration workflow tests:

```powershell
python -m pytest tests -q
```

The `test_hapi_*` tests are marked as integration tests. They skip with a clear
reason when HAPI is unavailable, so offline tests do not depend on Docker. To
require a live HAPI server and fail instead of skipping:

```powershell
$env:HAPI_REQUIRED = "1"
python -m pytest tests -m integration -q
```

Set `HAPI_FHIR_BASE_URL` when the HAPI server is running at a different address.
For example, `http://localhost:8080/fhir`.

Hospital A (CSV) and Hospital B (JSON) synthetic datasets can be normalized and
validated through the service functions exercised by `tests/test_data_ingestion.py`
and `tests/test_vital_sign_persistence.py`.

## Frontend (optional)

```powershell
Set-Location frontend
npm ci
npm run dev
```

## Environment and secrets

The application reads `DATABASE_URL` and optional LLM provider keys from the
process environment or a local `.env` file. Never commit `.env` files, API keys,
or real patient data. Offline integration tests do not require provider keys.
