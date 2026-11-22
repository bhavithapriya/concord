import logging
import math
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from pydantic import ValidationError

from app.schemas.common_patient import CommonPatient


DATA_DIR = Path(__file__).resolve().parents[3] / "data"
logger = logging.getLogger(__name__)


def load_hospital_a() -> pd.DataFrame:
    """
    Load Hospital A patient data from CSV.
    """
    file_path = DATA_DIR / "synthetic" / "hospital_a.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Hospital A dataset not found: {file_path}"
        )

    return pd.read_csv(file_path)


def load_hospital_b() -> list[dict[str, Any]]:
    """
    Load Hospital B patient data from JSON.
    """
    file_path = DATA_DIR / "synthetic" / "hospital_b.json"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Hospital B dataset not found: {file_path}"
        )

    return pd.read_json(file_path).to_dict(orient="records")


def clean_string(value: Any) -> str | None:
    """
    Convert a source value into a clean string.

    Pandas NaN/None values become None.
    Numeric values are converted to strings.
    """
    if value is None or not pd.api.types.is_scalar(value):
        return None
    if pd.isna(value):
        return None

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value).strip()


def clean_date(value: Any):
    """
    Convert source dates in the supported DD/MM/YYYY or YYYY-MM-DD formats.
    """
    if value is None or (
        pd.api.types.is_scalar(value) and pd.isna(value)
    ):
        return None
    if not pd.api.types.is_scalar(value):
        return None

    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    text = str(value).strip()
    for date_format in (
    "%d/%m/%Y",
    "%Y-%m-%d",
    "%d-%b-%Y",
    "%d-%B-%Y"):

        try:
            return datetime.strptime(text, date_format).date()
        except ValueError:
            continue

    return None


def clean_float(value: Any) -> float | None:
    """
    Convert numeric source values into float.
    """
    if value is None or (
        pd.api.types.is_scalar(value) and pd.isna(value)
    ):
        return None

    try:
        converted = float(value)
    except (TypeError, ValueError):
        return None
    return converted if math.isfinite(converted) else None


def normalize_hospital_a(df: pd.DataFrame) -> list[dict[str, Any]]:
    """
    Normalize Hospital A records into the Concord common structure.
    """

    records = []

    for _, row in df.iterrows():
        record = {
            "source_patient_id": clean_string(row["Patient_ID"]),
            "first_name": clean_string(row["First_Name"]),
            "last_name": clean_string(row["Last_Name"]),
            "middle_name": clean_string(row["Middle_Name"]),
            "date_of_birth": clean_date(row["DOB"]),
            "gender": clean_string(row["Gender"]),

            "phone": clean_string(row["Phone"]),
            "email": clean_string(row["Email"]),
            "address": clean_string(row["Address"]),
            "postal_code": clean_string(row["Postal_Code"]),
            "marital_status": clean_string(row["Marital_Status"]),

            "encounters": [
                {
                    "encounter_id": clean_string(row["Encounter_ID"]),
                    "type": clean_string(row["Encounter_Type"]),
                    "encounter_date": clean_date(row["Encounter_Date"]),
                    "reason": clean_string(row["Encounter_Reason"]),
                    "status": clean_string(row["Encounter_Status"]),
                }
            ],

            "conditions": [
                {
                    "diagnosis": clean_string(row["Diagnosis"]),
                    "code": clean_string(row["Diagnosis_Code"]),
                    "description": clean_string(
                        row["Diagnosis_Description"]
                    ),
                    "status": clean_string(row["Diagnosis_Status"]),
                    "onset_date": clean_date(
                        row["Diagnosis_Onset_Date"]
                    ),
                }
            ],

            "medications": [
                {
                    "medication": clean_string(row["Medication"]),
                    "code": clean_string(row["Medication_Code"]),
                    "dose": clean_string(row["Dose"]),
                    "unit": clean_string(row["Dose_Unit"]),
                    "route": clean_string(row["Route"]),
                    "frequency": clean_string(row["Frequency"]),
                    "status": clean_string(row["Medication_Status"]),
                }
            ],

            "observations": [
                {
                    "test": clean_string(row["Lab_Test"]),
                    "code": clean_string(row["Lab_Code"]),
                    "value": clean_float(row["Lab_Value"]),
                    "unit": clean_string(row["Lab_Unit"]),
                    "reference_range": clean_string(
                        row["Reference_Range"]
                    ),
                    "observation_date": clean_date(row["Lab_Date"]),
                }
            ],

            "vital_signs": [
                {
                    "blood_pressure": clean_string(
                        row["Blood_Pressure"]
                    ),
                    "heart_rate": clean_float(row["Heart_Rate"]),
                    "temperature": clean_float(row["Temperature"]),
                    "respiratory_rate": clean_float(
                        row["Respiratory_Rate"]
                    ),
                    "spo2": clean_float(row["SpO2"]),
                    "weight": clean_float(row["Weight"]),
                    "height": clean_float(row["Height"]),
                    "vital_date": clean_date(row["Vital_Date"]),
                }
            ],

            "procedures": [
                {
                    "procedure": clean_string(row["Procedure"]),
                    "code": clean_string(row["Procedure_Code"]),
                    "procedure_date": clean_date(
                        row["Procedure_Date"]
                    ),
                    "status": clean_string(row["Procedure_Status"]),
                }
            ],

            "allergies": [
                {
                    "allergen": clean_string(row["Allergen"]),
                    "reaction": clean_string(row["Reaction"]),
                    "severity": clean_string(row["Severity"]),
                    "status": clean_string(row["Allergy_Status"]),
                }
            ],
        }

        records.append(record)

    return records


def validate_hospital_a_records(
    records: list[dict[str, Any]],
) -> list[CommonPatient]:
    """
    Validate normalized Hospital A records.
    """

    validated_records = []

    for index, record in enumerate(records, start=1):
        try:
            validated_record = CommonPatient.model_validate(record)
            validated_records.append(validated_record)

        except ValidationError as exc:
            logger.warning(
                "Hospital A record %s rejected during validation (%s)",
                index,
                type(exc).__name__,
            )

    return validated_records

def normalize_hospital_b(
    records: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """
    Normalize Hospital B JSON records into the Concord common structure.
    """

    normalized_records = []

    for record in records:
        patient = record.get("patient", {})
        contact = patient.get("contact", {})
        location = patient.get("location", {})

        # -------------------------
        # Encounters
        # -------------------------
        normalized_encounters = []

        for item in record.get("encounters", []):
            normalized_encounters.append(
                {
                    "encounter_id": clean_string(
                        item.get("encounterId")
                    ),
                    "type": clean_string(item.get("type")),
                    "encounter_date": clean_date(
                        item.get("date")
                    ),
                    "reason": clean_string(item.get("reason")),
                    "status": clean_string(item.get("status")),
                }
            )

        # -------------------------
        # Conditions
        # -------------------------
        normalized_conditions = []

        for item in record.get("conditions", []):
            normalized_conditions.append(
                {
                    "diagnosis": clean_string(
                        item.get("description")
                    ),
                    "code": clean_string(item.get("code")),
                    "description": clean_string(
                        item.get("description")
                    ),
                    "status": clean_string(item.get("status")),
                    "onset_date": clean_date(
                        item.get("onsetDate")
                    ),
                }
            )

        # -------------------------
        # Medications
        # -------------------------
        normalized_medications = []

        for item in record.get("medications", []):
            normalized_medications.append(
                {
                    "medication": clean_string(
                        item.get("name")
                    ),
                    "code": clean_string(
                        item.get("rxnormCode")
                    ),
                    "dose": clean_string(item.get("dose")),
                    "unit": clean_string(
                        item.get("doseUnit")
                    ),
                    "route": clean_string(item.get("route")),
                    "frequency": clean_string(
                        item.get("frequency")
                    ),
                    "status": clean_string(
                        item.get("status")
                    ),
                }
            )

        # -------------------------
        # Observations
        # -------------------------
        normalized_observations = []

        for item in record.get("observations", []):
            normalized_observations.append(
                {
                    "test": clean_string(item.get("name")),
                    "code": clean_string(
                        item.get("loincCode")
                    ),
                    "value": clean_float(item.get("value")),
                    "unit": clean_string(item.get("unit")),
                    "reference_range": clean_string(
                        item.get("referenceRange")
                    ),
                    "observation_date": clean_date(
                        item.get("date")
                    ),
                }
            )

        # -------------------------
        # Vital Signs
        # -------------------------
        normalized_vitals = []

        for item in record.get("vitals", []):
            normalized_vitals.append(
                {
                    "blood_pressure": clean_string(
                        item.get("bloodPressure")
                    ),
                    "heart_rate": clean_float(
                        item.get("heartRate")
                    ),
                    "temperature": clean_float(
                        item.get("temperature")
                    ),
                    "respiratory_rate": clean_float(
                        item.get("respiratoryRate")
                    ),
                    "spo2": clean_float(item.get("spo2")),
                    "weight": clean_float(
                        item.get("weightKg")
                    ),
                    "weight_unit": (
                        "kg" if clean_float(item.get("weightKg")) is not None else None
                    ),
                    "height": clean_float(
                        item.get("heightCm")
                    ),
                    "height_unit": (
                        "cm" if clean_float(item.get("heightCm")) is not None else None
                    ),
                    "vital_date": clean_date(
                        item.get("date")
                    ),
                }
            )

        # -------------------------
        # Procedures
        # -------------------------
        normalized_procedures = []

        for item in record.get("procedures", []):
            normalized_procedures.append(
                {
                    "procedure": clean_string(
                        item.get("name")
                    ),
                    "code": clean_string(
                        item.get("code")
                    ),
                    "procedure_date": clean_date(
                        item.get("date")
                    ),
                    "status": clean_string(
                        item.get("status")
                    ),
                }
            )

        # -------------------------
        # Allergies
        # -------------------------
        normalized_allergies = []

        for item in record.get("allergies", []):
            normalized_allergies.append(
                {
                    "allergen": clean_string(
                        item.get("allergen")
                    ),
                    "reaction": clean_string(
                        item.get("reaction")
                    ),
                    "severity": clean_string(
                        item.get("severity")
                    ),
                    "status": clean_string(
                        item.get("status")
                    ),
                }
            )

        # -------------------------
        # Final Common Patient
        # -------------------------
        normalized_record = {
            "source_patient_id": clean_string(
                record.get("MRN")
            ),

            "first_name": clean_string(
                patient.get("firstName")
            ),
            "last_name": clean_string(
                patient.get("lastName")
            ),
            "middle_name": clean_string(
                patient.get("middleInitial")
            ),

            "date_of_birth": clean_date(
                patient.get("birthDate")
            ),
            "gender": clean_string(
                patient.get("sex")
            ),

            "phone": clean_string(
                contact.get("phoneNumber")
            ),
            "email": clean_string(
                contact.get("emailAddress")
            ),

            "address": clean_string(
                location.get("street")
            ),
            "postal_code": clean_string(
                location.get("postalCode")
            ),
            "marital_status": clean_string(
                patient.get("maritalStatus")
            ),

            "encounters": normalized_encounters,
            "conditions": normalized_conditions,
            "medications": normalized_medications,
            "observations": normalized_observations,
            "vital_signs": normalized_vitals,
            "procedures": normalized_procedures,
            "allergies": normalized_allergies,
        }

        normalized_records.append(normalized_record)

    return normalized_records

def validate_hospital_b_records(
    records: list[dict[str, Any]],
) -> list[CommonPatient]:
    """
    Validate normalized Hospital B records.
    """

    validated_records = []

    for index, record in enumerate(records, start=1):
        try:
            validated_record = CommonPatient.model_validate(record)
            validated_records.append(validated_record)

        except ValidationError as exc:
            logger.warning(
                "Hospital B record %s rejected during validation (%s)",
                index,
                type(exc).__name__,
            )

    return validated_records