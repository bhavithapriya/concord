import io
import json
import logging
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import pandas as pd
from pydantic import ValidationError
from sqlalchemy import inspect, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.hospital import HospitalRegistry
from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.schemas.common_patient import CommonPatient
from app.schemas.ingestion import IngestionIssue, IngestionResponse
from app.services.clinical_repository import save_clinical_records
from app.services.data_ingestion import (
    clean_date,
    clean_float,
    clean_string,
    normalize_hospital_a,
    normalize_hospital_b,
)


MAX_UPLOAD_BYTES = 5 * 1024 * 1024
logger = logging.getLogger(__name__)

HOSPITAL_A_COLUMNS = (
    "Patient_ID",
    "First_Name",
    "Last_Name",
    "Middle_Name",
    "DOB",
    "Gender",
    "Phone",
    "Email",
    "Address",
    "Postal_Code",
    "Marital_Status",
    "Encounter_ID",
    "Encounter_Type",
    "Encounter_Date",
    "Encounter_Reason",
    "Encounter_Status",
    "Diagnosis",
    "Diagnosis_Code",
    "Diagnosis_Description",
    "Diagnosis_Status",
    "Diagnosis_Onset_Date",
    "Medication",
    "Medication_Code",
    "Dose",
    "Dose_Unit",
    "Route",
    "Frequency",
    "Medication_Status",
    "Lab_Test",
    "Lab_Code",
    "Lab_Value",
    "Lab_Unit",
    "Reference_Range",
    "Lab_Date",
    "Blood_Pressure",
    "Heart_Rate",
    "Temperature",
    "Respiratory_Rate",
    "SpO2",
    "Weight",
    "Height",
    "Vital_Date",
    "Procedure",
    "Procedure_Code",
    "Procedure_Date",
    "Procedure_Status",
    "Allergen",
    "Reaction",
    "Severity",
    "Allergy_Status",
)
HOSPITAL_A_REQUIRED_COLUMNS = {
    "Patient_ID",
    "First_Name",
    "Last_Name",
    "DOB",
    "Gender",
}
HOSPITAL_A_NUMERIC_COLUMNS = {
    "Lab_Value": "observations.value",
    "Heart_Rate": "vital_signs.heart_rate",
    "Temperature": "vital_signs.temperature",
    "Respiratory_Rate": "vital_signs.respiratory_rate",
    "SpO2": "vital_signs.spo2",
    "Weight": "vital_signs.weight",
    "Height": "vital_signs.height",
}
HOSPITAL_A_DATE_COLUMNS = {
    "DOB": "date_of_birth",
    "Encounter_Date": "encounters.encounter_date",
    "Diagnosis_Onset_Date": "conditions.onset_date",
    "Lab_Date": "observations.observation_date",
    "Vital_Date": "vital_signs.vital_date",
    "Procedure_Date": "procedures.procedure_date",
}
DEMOGRAPHIC_FIELDS = (
    "first_name",
    "last_name",
    "middle_name",
    "date_of_birth",
    "gender",
)
PATIENT_COLUMNS = {
    "first_name",
    "last_name",
    "middle_name",
    "date_of_birth",
    "gender",
    "phone",
    "email",
    "address",
    "postal_code",
    "marital_status",
}
CLINICAL_FIELDS = (
    "encounters",
    "conditions",
    "medications",
    "observations",
    "vital_signs",
    "procedures",
    "allergies",
)


class IngestionInputError(Exception):
    def __init__(self, status_code: int, message: str):
        super().__init__(message)
        self.status_code = status_code


class IngestionPersistenceError(Exception):
    pass


@dataclass
class _PatientRecord:
    record_number: int
    source_patient_id: str | None
    data: dict[str, Any]
    rejection_fields: tuple[str, ...] = ()
    rejection_message: str = "This source ID occurs more than once in the upload."


def _issue(
    record_number: int,
    field: str,
    message: str,
    source_patient_id: str | None = None,
) -> IngestionIssue:
    return IngestionIssue(
        record_number=record_number,
        source_patient_id=source_patient_id,
        field=field,
        message=message,
    )


def _has_source_value(value: Any) -> bool:
    if value is None:
        return False
    if pd.api.types.is_scalar(value) and pd.isna(value):
        return False
    return value != ""


def _parse_hospital_a(
    content: bytes,
) -> tuple[list[_PatientRecord], int, list[IngestionIssue]]:
    try:
        dataframe = pd.read_csv(io.BytesIO(content), dtype=str)
    except (UnicodeDecodeError, pd.errors.ParserError, ValueError):
        raise IngestionInputError(400, "The CSV file could not be parsed.") from None

    missing = HOSPITAL_A_REQUIRED_COLUMNS.difference(dataframe.columns)
    if missing:
        raise IngestionInputError(
            422,
            "The Hospital A CSV is missing required columns: "
            + ", ".join(sorted(missing)),
        )

    source_rows = len(dataframe.index)
    if source_rows == 0:
        raise IngestionInputError(422, "The CSV file contains no patient records.")
    dataframe = dataframe.reindex(columns=HOSPITAL_A_COLUMNS)
    normalized_rows = normalize_hospital_a(dataframe)
    grouped: dict[str, list[tuple[int, dict[str, Any]]]] = defaultdict(list)
    no_id_rows: list[tuple[int, dict[str, Any]]] = []
    warnings: list[IngestionIssue] = []

    for row_index, (raw_row, normalized) in enumerate(
        zip(dataframe.to_dict(orient="records"), normalized_rows),
        start=1,
    ):
        for column, field_name in HOSPITAL_A_DATE_COLUMNS.items():
            raw_value = raw_row.get(column)
            if _has_source_value(raw_value) and clean_date(raw_value) is None:
                warnings.append(
                    _issue(
                        row_index,
                        field_name,
                        "The source date is invalid and was not interpreted.",
                        normalized.get("source_patient_id"),
                    )
                )
        for column, field_name in HOSPITAL_A_NUMERIC_COLUMNS.items():
            raw_value = raw_row.get(column)
            if _has_source_value(raw_value) and clean_float(raw_value) is None:
                warnings.append(
                    _issue(
                        row_index,
                        field_name,
                        "The source measurement is invalid and was not interpreted.",
                        normalized.get("source_patient_id"),
                    )
                )
                if column == "Lab_Value":
                    normalized["observations"] = []

        source_patient_id = normalized.get("source_patient_id")
        if source_patient_id:
            grouped[source_patient_id].append((row_index, normalized))
        else:
            no_id_rows.append((row_index, normalized))

    records: list[_PatientRecord] = []
    for source_patient_id, rows in grouped.items():
        merged: dict[str, Any] = {
            "source_patient_id": source_patient_id,
            **{field: None for field in PATIENT_COLUMNS},
            **{field: [] for field in CLINICAL_FIELDS},
        }
        conflicting_fields: set[str] = set()
        optional_conflicts: set[str] = set()

        for _, row in rows:
            for field in PATIENT_COLUMNS:
                value = row.get(field)
                if value is None or value == "":
                    continue
                current = merged[field]
                if current is None or current == "":
                    merged[field] = value
                elif field in DEMOGRAPHIC_FIELDS:
                    same = (
                        current == value
                        if field == "date_of_birth"
                        else str(current).strip().casefold()
                        == str(value).strip().casefold()
                    )
                    if not same:
                        conflicting_fields.add(field)
                elif current != value:
                    optional_conflicts.add(field)

            for field in CLINICAL_FIELDS:
                merged[field].extend(row.get(field) or [])

        records.append(
            _PatientRecord(
                rows[0][0],
                source_patient_id,
                merged,
                tuple(sorted(conflicting_fields)),
                "Conflicting demographic values were found for this source ID.",
            )
        )
        for field in sorted(optional_conflicts):
            warnings.append(
                _issue(
                    rows[0][0],
                    field,
                    "Multiple optional values were found; the first value was retained.",
                    source_patient_id,
                )
            )

    for row_number, row in no_id_rows:
        records.append(
            _PatientRecord(
                row_number,
                None,
                {
                    **row,
                    **{field: row.get(field) or [] for field in CLINICAL_FIELDS},
                },
            )
        )
    records.sort(key=lambda item: item.record_number)
    return records, source_rows, warnings


def _parse_hospital_b(
    content: bytes,
) -> tuple[list[_PatientRecord], int, list[IngestionIssue]]:
    def reject_nonstandard_constant(constant: str) -> None:
        raise ValueError(f"{constant} is not valid JSON.")

    try:
        decoded = content.decode("utf-8-sig")
        source_records = json.loads(
            decoded,
            parse_constant=reject_nonstandard_constant,
        )
    except (UnicodeDecodeError, ValueError):
        raise IngestionInputError(400, "The JSON file could not be parsed.") from None

    if not isinstance(source_records, list) or not all(
        isinstance(record, dict) for record in source_records
    ):
        raise IngestionInputError(
            422,
            "Hospital B JSON must contain a list of patient records.",
        )
    if not source_records:
        raise IngestionInputError(422, "The JSON file contains no patient records.")
    if any(
        not isinstance(record.get("patient"), dict)
        or not isinstance(record.get("patient", {}).get("contact", {}), dict)
        or not isinstance(record.get("patient", {}).get("location", {}), dict)
        or any(
            not isinstance(record.get(collection, []), list)
            for collection in CLINICAL_FIELDS
            if collection != "vital_signs"
        )
        or not isinstance(record.get("vitals", []), list)
        or any(
            not isinstance(item, dict)
            for collection in (
                "encounters",
                "conditions",
                "medications",
                "observations",
                "procedures",
                "allergies",
                "vitals",
            )
            for item in record.get(collection, [])
        )
        for record in source_records
    ):
        raise IngestionInputError(
            422,
            "The Hospital B JSON structure is invalid.",
        )

    normalized = normalize_hospital_b(source_records)
    warnings: list[IngestionIssue] = []
    date_fields = (("birthDate", "date_of_birth"),)
    for index, record in enumerate(source_records, start=1):
        source_patient_id = clean_string(record.get("MRN"))
        raw_patient = record.get("patient", {})
        for key, field_name in date_fields:
            raw_value = raw_patient.get(key)
            if _has_source_value(raw_value) and clean_date(raw_value) is None:
                warnings.append(
                    _issue(
                        index,
                        field_name,
                        "The source date is invalid and was not interpreted.",
                        source_patient_id,
                    )
                )
        for collection, date_key, field_name in (
            ("encounters", "date", "encounters.encounter_date"),
            ("conditions", "onsetDate", "conditions.onset_date"),
            ("observations", "date", "observations.observation_date"),
            ("vitals", "date", "vital_signs.vital_date"),
            ("procedures", "date", "procedures.procedure_date"),
        ):
            for item in record.get(collection, []):
                raw_value = item.get(date_key)
                if _has_source_value(raw_value) and clean_date(raw_value) is None:
                    warnings.append(
                        _issue(
                            index,
                            field_name,
                            "The source date is invalid and was not interpreted.",
                            source_patient_id,
                        )
                    )
        invalid_observation_indexes: set[int] = set()
        for collection, value_key, field_name in (
            ("observations", "value", "observations.value"),
            ("vitals", "heartRate", "vital_signs.heart_rate"),
            ("vitals", "temperature", "vital_signs.temperature"),
            ("vitals", "respiratoryRate", "vital_signs.respiratory_rate"),
            ("vitals", "spo2", "vital_signs.spo2"),
            ("vitals", "weightKg", "vital_signs.weight"),
            ("vitals", "heightCm", "vital_signs.height"),
        ):
            for item_index, item in enumerate(record.get(collection, [])):
                raw_value = item.get(value_key)
                if _has_source_value(raw_value) and clean_float(raw_value) is None:
                    warnings.append(
                        _issue(
                            index,
                            field_name,
                            "The source measurement is invalid and was not interpreted.",
                            source_patient_id,
                        )
                    )
                    if collection == "observations":
                        invalid_observation_indexes.add(item_index)
        if invalid_observation_indexes:
            normalized[index - 1]["observations"] = [
                item
                for item_index, item in enumerate(
                    normalized[index - 1]["observations"]
                )
                if item_index not in invalid_observation_indexes
            ]

    id_positions: dict[str, list[int]] = defaultdict(list)
    for index, record in enumerate(normalized, start=1):
        source_patient_id = record.get("source_patient_id")
        if source_patient_id:
            id_positions[source_patient_id].append(index)

    duplicate_ids = {
        source_id for source_id, positions in id_positions.items()
        if len(positions) > 1
    }
    records: list[_PatientRecord] = []
    for index, record in enumerate(normalized, start=1):
        source_patient_id = record.get("source_patient_id")
        rejection_fields = (
            ("source_patient_id",)
            if source_patient_id in duplicate_ids
            else ()
        )
        records.append(
            _PatientRecord(
                index,
                source_patient_id,
                record,
                rejection_fields,
            )
        )
    return records, len(source_records), warnings


def _validation_issues(
    error: ValidationError,
    record_number: int,
    source_patient_id: str | None,
) -> list[IngestionIssue]:
    issues: list[IngestionIssue] = []
    for item in error.errors(include_input=False):
        field = (
            ".".join(str(part) for part in item["loc"] if not isinstance(part, int))
            if item.get("loc")
            else "record"
        )
        message = (
            "This field is required."
            if item["type"] in {"missing", "string_too_short", "string_type"}
            else "This field must contain a valid date."
            if "date_of_birth" in field
            else "This field has an invalid value."
        )
        issues.append(_issue(record_number, field, message, source_patient_id))
    return issues


def ingest_upload(
    db: Session,
    *,
    file_name: str,
    content: bytes,
    source_system: str,
) -> IngestionResponse:
    """Validate, normalize, and atomically persist one hospital upload."""
    normalized_source = source_system.strip()
    extension = file_name.rsplit(".", 1)[-1].lower() if "." in file_name else ""
    expected_extension = {
        "Hospital A": "csv",
        "Hospital B": "json",
    }.get(normalized_source)
    if expected_extension is None:
        raise IngestionInputError(
            422,
            "Only Hospital A and Hospital B source formats are supported.",
        )
    if extension != expected_extension:
        if extension in {"xlsx", "xls"}:
            raise IngestionInputError(
                415,
                "Backend XLSX ingestion is not supported. Use Hospital A CSV or Hospital B JSON.",
            )
        raise IngestionInputError(
            415,
            f"{normalized_source} uploads must use .{expected_extension} files.",
        )
    if len(content) > MAX_UPLOAD_BYTES:
        raise IngestionInputError(413, "The upload exceeds the 5 MB limit.")
    if not content:
        raise IngestionInputError(400, "The uploaded file is empty.")

    if normalized_source == "Hospital A":
        normalized_records, source_rows, warnings = _parse_hospital_a(content)
    else:
        normalized_records, source_rows, warnings = _parse_hospital_b(content)

    errors: list[IngestionIssue] = []
    valid_records: list[tuple[int, CommonPatient]] = []
    for source_record in normalized_records:
        record_number = source_record.record_number
        record = source_record.data
        source_patient_id = source_record.source_patient_id
        if source_record.rejection_fields:
            for field in source_record.rejection_fields:
                errors.append(
                    _issue(
                        record_number,
                        field,
                        source_record.rejection_message,
                        source_patient_id,
                    )
                )
            continue
        try:
            patient = CommonPatient.model_validate(record)
        except ValidationError as exc:
            errors.extend(
                _validation_issues(exc, record_number, source_patient_id)
            )
            continue
        valid_records.append((record_number, patient))

    records: list[dict[str, Any]] = []
    skipped_records = 0
    clinical_counts = {
        "encounters": 0,
        "conditions": 0,
        "medications": 0,
        "observations": 0,
        "procedures": 0,
        "allergies": 0,
        "vital_signs": 0,
    }
    has_outer_transaction = db.in_transaction()
    has_hospital_registry = inspect(db.get_bind()).has_table(HospitalRegistry.__tablename__)
    try:
        transaction = db.begin_nested() if has_outer_transaction else db.begin()
        with transaction:
            valid_source_ids = [
                patient.source_patient_id for _, patient in valid_records
            ]
            if valid_source_ids:
                existing_ids = set(
                    db.scalars(
                        select(PatientSource.source_patient_id).where(
                            PatientSource.source_system == normalized_source,
                            PatientSource.source_patient_id.in_(valid_source_ids),
                        )
                    ).all()
                )
            else:
                existing_ids = set()

            for record_number, patient in valid_records:
                if patient.source_patient_id in existing_ids:
                  skipped_records += 1
                  continue

                concord_patient = ConcordPatient(
                    first_name=patient.first_name,
                    last_name=patient.last_name,
                    middle_name=patient.middle_name,
                    date_of_birth=patient.date_of_birth,
                    gender=patient.gender,
                    phone=patient.phone,
                    email=patient.email,
                    address=patient.address,
                    postal_code=patient.postal_code,
                    marital_status=patient.marital_status,
                )
                db.add(concord_patient)
                db.flush()

                source_record_id = uuid4()
                db.add(
                    PatientSource(
                        source_record_id=source_record_id,
                        concord_patient_id=concord_patient.concord_patient_id,
                        source_system=normalized_source,
                        source_patient_id=patient.source_patient_id,
                    )
                )
                db.flush()

                clinical_result = save_clinical_records(
                    db,
                    patient,
                    concord_patient.concord_patient_id,
                )
                for resource, count in clinical_result.saved.items():
                    clinical_counts[resource] = (
                        clinical_counts.get(resource, 0) + count
                    )
                for issue in clinical_result.rejected:
                    warnings.append(
                        _issue(
                            record_number,
                            f"{issue.resource_type}[{issue.record_number}].{issue.field}",
                            issue.message,
                            patient.source_patient_id,
                        )
                    )

                records.append(
                    {
                        "record_number": record_number,
                        "concord_patient_id": concord_patient.concord_patient_id,
                        "source_record_id": source_record_id,
                        "source_patient_id": patient.source_patient_id,
                    }
                )
            if (records or skipped_records > 0) and has_hospital_registry:
                norm_key = normalized_source.strip().casefold()
                for hospital in db.scalars(select(HospitalRegistry)).all():
                    if hospital.source_system.strip().casefold() == norm_key:
                        hospital.last_successful_exchange = datetime.now(timezone.utc)
            db.flush()
        if has_outer_transaction:
            db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception(
            "Ingestion transaction failed for source system %s; transaction rolled back.",
            normalized_source,
        )
        raise IngestionPersistenceError(
            "Database persistence failed. The upload transaction was rolled back."
        ) from None

    return IngestionResponse(
    dataset_name=file_name,
    source_system=normalized_source,
    total_records_received=len(normalized_records),
    source_rows_received=source_rows,
    processed_records=len(records),
    skipped_records=skipped_records,
    rejected_records=len(normalized_records) - len(records) - skipped_records,
    validation_warnings=warnings,
    errors=errors,
    records=records,
    clinical_records_saved=clinical_counts,
)
