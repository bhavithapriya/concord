# Concord — System Architecture

```mermaid
flowchart LR
    HA["Hospital A (CSV)"] --> ING["FastAPI Ingestion (/api/v1/ingestion)"]
    HB["Hospital B (JSON)"] --> ING
    ING --> PG["PostgreSQL (CommonPatient, PatientSource, Clinical)"]
    PG --> LG["LangGraph + OpenRouter Nemotron"]
    LG -->|MATCH / NO_MATCH / REVIEW| REV["Human Review Queue (/api/v1/reviews)"]
    REV -->|Authorized Decision| PG
    PG --> FHIR["FHIR R4 Transformers & Validator"]
    FHIR --> HAPI["HAPI FHIR R4 Server (:8080)"]
    UI["Next.js 14 Frontend (:3000)"] --> ING
    UI --> REV
    UI --> TERM["Terminology & Hospitals (/api/v1/terminology, /api/v1/hospitals)"]
```
