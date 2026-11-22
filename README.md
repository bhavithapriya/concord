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

Configure the required signing key and create an administrator account:

```powershell
$env:JWT_SECRET_KEY = python -c "import secrets; print(secrets.token_urlsafe(32))"
python scripts/create_admin.py
```

Keep the generated key in the current PowerShell session or a protected
secrets store; do not commit it. The admin script prompts for the account
email and password.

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
Set-Location backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API health route is `/api/v1/health`; interactive API documentation is at
`/docs`.

## Data ingestion and tests

The authenticated upload API accepts Hospital A CSV and Hospital B JSON files.
See [docs/data-ingestion.md](docs/data-ingestion.md) for request formats and
validation behavior. Source system and source patient IDs are mapped
idempotently, and clinical data is persisted alongside those mappings.

Missing Hospital A birth dates are preserved as unknown, not replaced with
invented values.

To compare records, submit their source record IDs to `POST
/api/v1/matching/run`. Matching is protected by authentication and produces a
candidate only. Submit the human decision to
`POST /api/v1/reviews/{match_result_id}/decision`. Only an approved `MATCH`
links the source records to the first source's Concord patient and moves the
other source's clinical records to that canonical patient. `NO_MATCH` keeps
their identities separate.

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

Set `HAPI_FHIR_BASE_URL` when HAPI runs at a different address, for example
`http://localhost:8080/fhir`.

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

The application reads `DATABASE_URL`, `JWT_SECRET_KEY`, and optional LLM
provider keys from the process environment or a local `.env` file. Never commit
`.env` files, API keys, signing keys, or real patient data. Offline integration
tests use a test-only signing key and do not require provider keys.
