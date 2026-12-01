# Concord — Final Presentation Outline

1. **Title:** Concord: Evaluating Robust Privacy-Preserving Patient Matching Under Imperfect Identifiers for FHIR-Based Cross-Hospital Interoperability
2. **Problem Statement & Research Gap:** Cross-hospital patient records suffer from missing/noisy identifiers, local terminology codes, and privacy constraints; naive auto-merging risks patient safety.
3. **Objectives:** Privacy-preserving normalization, LangGraph + LLM matching with `REVIEW` routing, human-in-the-loop governance, FHIR R4 interoperability, and four-role RBAC.
4. **Proposed Architecture:** Next.js 14 frontend, FastAPI backend, PostgreSQL + Alembic, LangGraph + OpenRouter Nemotron, HAPI FHIR R4.
5. **AI Matching Workflow & Human Review:** `MATCH`, `NO_MATCH`, `REVIEW` with immutable AI provenance and `with_for_update()` review locking.
6. **Privacy & Security:** Four-role RBAC, patient-specific masking/reveal, tamper-evident audit logging.
7. **FHIR Interoperability:** Patient, Encounter, Condition, MedicationRequest, Observation, Procedure, AllergyIntolerance → HAPI FHIR R4.
8. **Evaluation & Results:** 14-case synthetic baseline (`TP=2, TN=2, FP=0, FN=0, REVIEW=10, coverage=0.2857`); full backend suite **244 passed, 0 failed, 6 skipped**; live HAPI **23 passed**; PostgreSQL concurrency **5/5 passed**.
9. **Limitations & Future Scope:** Small synthetic evaluation set (not clinical validation), `SEC-03` reverse-proxy rate limiting, and multi-role interactive browser form testing.
