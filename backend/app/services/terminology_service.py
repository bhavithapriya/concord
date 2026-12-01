from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.clinical import Allergy, Condition, Medication, Observation, Procedure
from app.models.patient_source import PatientSource
from app.models.terminology import TerminologyMapping, TerminologyMappingHistory

TERMINOLOGY_DIR = Path(__file__).resolve().parents[3] / "data" / "terminology"

SUPPORTED_SYSTEMS = {"SNOMED CT", "LOINC", "ICD-10", "RxNorm", "UCUM"}

_SYSTEM_DIRS = {
    "SNOMED CT": "snomed",
    "LOINC": "loinc",
    "ICD-10": "icd10",
    "RxNorm": "rxnorm",
    "UCUM": "ucum",
}


@lru_cache(maxsize=8)
def _load_reference_codes(system: str) -> set[str]:
    """Load known reference codes for a supported terminology system from CSVs."""
    subdir = _SYSTEM_DIRS.get(system)
    if not subdir:
        return set()
    folder = TERMINOLOGY_DIR / subdir
    if not folder.exists():
        return set()

    codes: set[str] = set()
    for csv_path in folder.glob("*.csv"):
        with csv_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                code = (
                    row.get("code")
                    or row.get("loinc_num")
                    or row.get("concept_id")
                    or ""
                ).strip()
                if code:
                    codes.add(code)
    return codes


def evaluate_validation_status(
    *,
    mapping_status: str,
    target_system: str | None,
    target_code: str | None,
) -> str:
    """Determine validation_status without ever fabricating or assuming validity."""
    if mapping_status == "rejected":
        return "rejected"
    if not target_system or not target_code or not target_code.strip():
        return "unmapped"
    if target_system not in SUPPORTED_SYSTEMS:
        return "unvalidated"
    known_codes = _load_reference_codes(target_system)
    if target_code.strip() in known_codes:
        return "validated"
    return "unvalidated"


def record_mapping_history(
    db: Session,
    *,
    mapping: TerminologyMapping,
    action: str,
    previous_status: str | None,
    previous_target_system: str | None,
    previous_target_code: str | None,
    changed_by: str,
    notes: str | None = None,
) -> TerminologyMappingHistory:
    entry = TerminologyMappingHistory(
        mapping_id=mapping.id,
        action=action,
        previous_status=previous_status,
        new_status=mapping.mapping_status,
        previous_target_system=previous_target_system,
        previous_target_code=previous_target_code,
        new_target_system=mapping.target_system,
        new_target_code=mapping.target_code,
        validation_status=mapping.validation_status,
        notes=notes,
        changed_by=changed_by,
    )
    db.add(entry)
    return entry


def identify_unmapped_codes(db: Session, limit: int = 100) -> list[dict]:
    """Find clinical codes in the database that lack an approved/corrected mapping."""
    mapped_rows = db.execute(
        select(
            TerminologyMapping.source_system,
            TerminologyMapping.source_code,
            TerminologyMapping.domain,
        ).where(TerminologyMapping.mapping_status.in_(["approved", "corrected"]))
    ).all()
    mapped_keys = {(r[0], r[1], r[2]) for r in mapped_rows}

    candidates: list[dict] = []

    def _collect(model, code_col, display_col, domain: str) -> None:
        stmt = (
            select(
                PatientSource.source_system,
                code_col,
                func.max(display_col),
                func.count(),
            )
            .join(
                PatientSource,
                PatientSource.concord_patient_id == model.concord_patient_id,
            )
            .where(code_col.is_not(None), code_col != "")
            .group_by(PatientSource.source_system, code_col)
        )
        for source_system, source_code, source_display, count in db.execute(stmt).all():
            if (source_system, source_code, domain) not in mapped_keys:
                candidates.append(
                    {
                        "source_system": source_system,
                        "source_code": source_code,
                        "source_display": source_display,
                        "domain": domain,
                        "occurrence_count": int(count),
                    }
                )

    _collect(Condition, Condition.code, Condition.description, "Condition")
    _collect(Observation, Observation.code, Observation.test, "Lab")
    _collect(
        Medication,
        Medication.code,
        getattr(Medication, "medication", Medication.code),
        "Medication",
    )
    _collect(
        Procedure,
        Procedure.code,
        getattr(Procedure, "name", getattr(Procedure, "description", Procedure.code)),
        "Procedure",
    )
    if hasattr(Allergy, "code"):
        _collect(
            Allergy,
            Allergy.code,
            getattr(Allergy, "substance", getattr(Allergy, "allergen", Allergy.code)),
            "Allergy",
        )

    candidates.sort(key=lambda item: item["occurrence_count"], reverse=True)
    return candidates[:limit]
