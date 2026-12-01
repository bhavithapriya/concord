# Final Acceptance Testing — Item 5: Authenticated Performance & Reliability Benchmark

**Date:** 2026-11-30  
**Environment:** Backend `http://127.0.0.1:8000`, PostgreSQL `localhost:5432`, HAPI FHIR `http://localhost:8080/fhir`, Python `3.14.7`.

## Measured API Latency (`n=20`, `workers=4`)
| Endpoint | Status | Ok / Total | Avg | Median | p95 | Throughput |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `GET /api/v1/health` | **PASS** | 20 / 20 | 19.7 ms | 10.7 ms | 53.1 ms | 188.5 req/s |
| `GET /api/v1/patients/` (unauth `401`) | **PASS** | 20 / 20 | 16.6 ms | 17.4 ms | 32.1 ms | 198.2 req/s |
| Authenticated `GET /api/v1/patients/`, `/reviews/`, `/dashboard/summary`, `/matching/run` | **NOT TESTED** | — | — | — | — | Requires live user credentials in benchmark script. |

## PostgreSQL Concurrency & Reliability (`PASS`)
- `tests/test_reviews_pg_concurrency.py`: **5/5 passed** against live PostgreSQL (`localhost:5432`).
