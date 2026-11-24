"""
Lightweight End-to-End Workflow Orchestration Service for Concord.

Orchestrates the complete clinical interoperability pipeline:
Hospital A/B Data Ingestion -> Patient Identity Resolution (LangGraph AI Agent)
-> Human Review (if needed) -> Canonical Patient Record Update
-> FHIR R4 Transformation -> HAPI FHIR Export.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.models.match_result import MatchResult
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.review_record import ReviewRecord
from app.schemas.common_patient import CommonPatient
from app.schemas.fhir import FhirConversionResponse
from app.services.ai_matching import run_patient_matching
from app.services.identity_resolution import apply_reviewed_identity_decision
from app.services.patient_ingestion import ingest_source_patients
from app.services.patient_mapper import db_patient_to_common_patient
from fhir.allergy_transformer import common_patient_to_fhir_allergies
from fhir.condition_transformer import common_patient_to_fhir_conditions
from fhir.encounter_transformer import common_patient_to_fhir_encounters
from fhir.hapi_client import execute_transaction_bundle
from fhir.medication_transformer import common_patient_to_fhir_medications
from fhir.observation_transformer import common_patient_to_fhir_observations
from fhir.patient_transformer import common_patient_to_fhir
from fhir.procedure_transformer import common_patient_to_fhir_procedures
from fhir.validator import validate_fhir_bundle, validate_fhir_resource
from app.services.fhir_service import patient_model_to_common

logger = logging.getLogger(__name__)


def ingest_hospital_data(
    db: Session,
    source_system: str,
    patients: list[CommonPatient],
) -> dict[str, Any]:
    """Ingest a batch of normalized patient records from Hospital A or B."""
    result = ingest_source_patients(db, source_system, patients)
    record_audit_event(
        user="system",
        action=f"Ingested {source_system} data",
        resource=f"{source_system}: {result.get('imported_count', 0)} patients",
        category="Ingestion",
        result="Success",
        details={
            "source_system": source_system,
            "imported_count": result.get("imported_count", 0),
        },
    )
    return result


def resolve_patient_identity(
    db: Session,
    source_a_record_id: UUID,
    source_b_record_id: UUID,
    auto_apply_match: bool = False,
) -> dict[str, Any]:
    """
    Run LangGraph AI matching between Hospital A and Hospital B source records.

    Routing rules:
    - REVIEW: Saved to review queue, awaiting human decision.
    - MATCH: If auto_apply_match is True, merges identity immediately; otherwise requires human confirmation.
    - NO_MATCH: Retains separate patient identities; never merges.
    """
    patient_a = (
        db.query(PatientSource)
        .filter(
            (PatientSource.source_record_id == source_a_record_id)
            | (PatientSource.concord_patient_id == source_a_record_id)
        )
        .first()
    )
    patient_b = (
        db.query(PatientSource)
        .filter(
            (PatientSource.source_record_id == source_b_record_id)
            | (PatientSource.concord_patient_id == source_b_record_id)
        )
        .first()
    )

    if not patient_a or not patient_b:
        raise LookupError("One or both source patient records were not found.")

    if patient_a.source_system == patient_b.source_system:
        raise ValueError("Matching requires records from different source systems.")

    if patient_a.concord_patient_id == patient_b.concord_patient_id:
        return {
            "status": "ALREADY_LINKED",
            "decision": "MATCH",
            "confidence": 1.0,
            "concord_patient_id": patient_a.concord_patient_id,
        }

    common_a = db_patient_to_common_patient(db, patient_a)
    common_b = db_patient_to_common_patient(db, patient_b)

    ai_result = run_patient_matching(common_a, common_b)
    decision = ai_result["match_result"]
    confidence = ai_result["confidence"]

    match_result = MatchResult(
        match_result_id=uuid4(),
        source_a_record_id=patient_a.source_record_id,
        source_b_record_id=patient_b.source_record_id,
        decision=decision,
        confidence=confidence,
        matched_fields=[
            field
            for field, value in ai_result.get("comparison", {}).items()
            if value.get("match") is True
        ],
        conflicting_fields=[
            field
            for field, value in ai_result.get("comparison", {}).items()
            if value.get("match") is False
        ],
        terminology_mappings=[],
        reason="; ".join(
            [ai_result.get("llm_reason", ""), *ai_result.get("evidence", [])]
            if ai_result.get("llm_reason")
            else ai_result.get("evidence", [])
        ),
    )
    db.add(match_result)
    db.commit()
    db.refresh(match_result)

    linked_id: UUID | None = None
    if decision == "MATCH" and auto_apply_match:
        linked_id = apply_reviewed_identity_decision(
            db,
            patient_a.source_record_id,
            patient_b.source_record_id,
            decision="MATCH",
        )
        db.commit()

    record_audit_event(
        user="system",
        action="Patient Identity Resolution executed",
        resource=f"MatchResult {match_result.match_result_id}",
        category="Identity Resolution",
        result="Success",
        details={
            "decision": decision,
            "confidence": confidence,
            "auto_applied": bool(linked_id),
        },
    )

    return {
        "match_result_id": match_result.match_result_id,
        "decision": decision,
        "confidence": confidence,
        "matched_fields": match_result.matched_fields,
        "conflicting_fields": match_result.conflicting_fields,
        "reason": match_result.reason,
        "linked_concord_patient_id": linked_id,
    }


def complete_human_review(
    db: Session,
    match_result_id: UUID,
    human_decision: str,
    reviewer_email: str,
    correction: str | None = None,
) -> dict[str, Any]:
    """Process human review decision (MATCH / NO_MATCH)."""
    match_result = db.get(MatchResult, match_result_id)
    if not match_result:
        raise LookupError("Match result not found.")

    norm_decision = human_decision.strip().upper()
    if norm_decision not in {"MATCH", "NO_MATCH"}:
        raise ValueError("human_decision must be MATCH or NO_MATCH.")

    linked_id: UUID | None = None
    if norm_decision == "MATCH":
        linked_id = apply_reviewed_identity_decision(
            db,
            match_result.source_a_record_id,
            match_result.source_b_record_id,
            "MATCH",
        )

    review = (
        db.query(ReviewRecord)
        .filter(ReviewRecord.match_result_id == match_result_id)
        .first()
    )
    if not review:
        review = ReviewRecord(
            match_result_id=match_result_id,
            ai_decision=match_result.decision,
        )
        db.add(review)

    review.human_decision = norm_decision
    review.correction = correction
    review.final_decision = norm_decision
    review.reviewer = reviewer_email
    match_result.decision = norm_decision

    db.commit()
    db.refresh(review)

    record_audit_event(
        user=reviewer_email,
        action="Human review decision recorded",
        resource=f"MatchResult {match_result_id}",
        category="Review decision",
        result="Success",
        details={
            "human_decision": norm_decision,
            "linked_concord_patient_id": str(linked_id) if linked_id else None,
        },
    )

    return {
        "review_id": review.review_id,
        "match_result_id": match_result_id,
        "human_decision": norm_decision,
        "linked_concord_patient_id": linked_id,
    }


def export_patient_to_fhir(
    db: Session,
    patient_id: UUID,
    submit_to_hapi: bool = True,
) -> dict[str, Any]:
    """
    Transform and export a confirmed canonical Concord patient record to FHIR R4.
    Rejects unresolved identities or patients pending review.
    """
    patient = db.get(ConcordPatient, patient_id)
    if not patient:
        raise LookupError("Concord patient not found.")

    source_records = (
        db.query(PatientSource)
        .filter(PatientSource.concord_patient_id == patient_id)
        .all()
    )

    # Protection: check for pending or conflicting reviews
    source_ids = [s.source_record_id for s in source_records]
    if source_ids:
        pending_matches = (
            db.query(MatchResult)
            .filter(
                (MatchResult.source_a_record_id.in_(source_ids))
                | (MatchResult.source_b_record_id.in_(source_ids)),
                MatchResult.decision == "REVIEW",
            )
            .all()
        )
        for pm in pending_matches:
            rev = (
                db.query(ReviewRecord)
                .filter(
                    ReviewRecord.match_result_id == pm.match_result_id,
                    ReviewRecord.human_decision.is_not(None),
                )
                .first()
            )
            if not rev:
                raise ValueError(
                    f"Patient {patient_id} has identity resolution cases pending human review. "
                    "Cannot export unconfirmed identity."
                )

    source_identifiers = [
        {
            "source_system": source.source_system,
            "source_patient_id": source.source_patient_id,
        }
        for source in source_records
    ]

    common_patient = patient_model_to_common(patient, db)
    fhir_patient = common_patient_to_fhir(
        common_patient,
        source_identifiers=source_identifiers,
    )

    clinical_resources = [
        *common_patient_to_fhir_encounters(common_patient),
        *common_patient_to_fhir_conditions(common_patient),
        *common_patient_to_fhir_medications(common_patient),
        *common_patient_to_fhir_observations(common_patient),
        *common_patient_to_fhir_procedures(common_patient),
        *common_patient_to_fhir_allergies(common_patient),
    ]

    patient_reference = f"Patient/{fhir_patient['id']}"
    for res in clinical_resources:
        if "subject" in res:
            res["subject"]["reference"] = patient_reference
        if "patient" in res:
            res["patient"]["reference"] = patient_reference

    all_resources = [fhir_patient, *clinical_resources]
    validation_errors = []
    for res in all_resources:
        is_valid, errors = validate_fhir_resource(res)
        if not is_valid:
            validation_errors.append(
                {
                    "resourceType": res.get("resourceType"),
                    "resourceId": res.get("id"),
                    "errors": errors,
                }
            )

    if validation_errors:
        raise ValueError(f"Generated FHIR resources failed validation: {validation_errors}")

    transaction_bundle = {
        "resourceType": "Bundle",
        "type": "transaction",
        "entry": [
            {
                "resource": res,
                "request": {
                    "method": "PUT",
                    "url": f"{res['resourceType']}/{res['id']}",
                },
            }
            for res in all_resources
        ],
    }

    is_bundle_valid, bundle_errors = validate_fhir_bundle(transaction_bundle)
    if not is_bundle_valid:
        raise ValueError(f"Transaction Bundle failed validation: {bundle_errors}")

    hapi_resources = []
    if submit_to_hapi:
        transaction_response = execute_transaction_bundle(transaction_bundle)
        response_entries = transaction_response.get("entry", [])
        for res, resp_entry in zip(all_resources, response_entries):
            resp_info = resp_entry.get("response", {})
            location = resp_info.get("location", "")
            hapi_id = res["id"]
            if location:
                hapi_id = location.split("/_history/")[0].rstrip("/").split("/")[-1]
            hapi_resources.append(
                {
                    "resourceType": res["resourceType"],
                    "concord_resource_id": res.get("id"),
                    "hapi_resource_id": hapi_id,
                    "response": resp_info,
                }
            )

    record_audit_event(
        user="system",
        action="FHIR conversion and export executed",
        resource=f"Patient {patient_id}",
        category="FHIR Interoperability",
        result="Success",
        details={
            "concord_patient_id": str(patient_id),
            "resource_count": len(all_resources),
            "submitted_to_hapi": submit_to_hapi,
        },
    )

    return {
        "concord_patient_id": patient_id,
        "hapi_patient_id": fhir_patient["id"],
        "resource_count": len(all_resources),
        "resources": all_resources,
        "hapi": {
            "resource_count": len(hapi_resources),
            "resources": hapi_resources,
        },
    }
