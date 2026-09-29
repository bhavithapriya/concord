from pathlib import Path
from typing import Any

import pandas as pd

from backend.app.schemas.common_patient import CommonPatient


DATA_DIR = Path(__file__).resolve().parents[3] / "data"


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
    if pd.isna(value):
        return None

    if isinstance(value, float) and value.is_integer():
        return str(int(value))

    return str(value).strip()


def clean_date(value: Any):
    """
    Convert Hospital A dates from DD/MM/YYYY
    into Python date objects.
    """
    if pd.isna(value):
        return None

    parsed_date = pd.to_datetime(
        value,
        format="%d/%m/%Y",
        errors="coerce",
    )

    if pd.isna(parsed_date):
        return None

    return parsed_date.date()


def clean_float(value: Any) -> float | None:
    """
    Convert numeric source values into float.
    """
    if pd.isna(value):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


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
    Validate normalized Hospital A records
    using the Concord CommonPatient Pydantic schema.
    """

    validated_records = []

    for record in records:
        validated_record = CommonPatient.model_validate(record)
        validated_records.append(validated_record)

    return validated_records