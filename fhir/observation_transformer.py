import csv
import math
from pathlib import Path

from app.schemas.common_patient import CommonPatient


def _load_loinc_codes() -> set[str]:
    reference_path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "terminology"
        / "loinc"
        / "loinc_codes.csv"
    )
    with reference_path.open(encoding="utf-8-sig", newline="") as reference_file:
        reader = csv.DictReader(reference_file)
        if "loinc_code" not in (reader.fieldnames or []):
            raise ValueError(f"Invalid LOINC reference table: {reference_path}")
        return {
            row["loinc_code"].strip()
            for row in reader
            if row.get("loinc_code", "").strip()
        }


_SUPPORTED_LOINC_CODES = _load_loinc_codes()


def _blood_pressure_observation(
    patient_id: str,
    vital_index: int,
    blood_pressure: str,
    vital_date: str | None,
    vital_sign_id: str | None = None,
) -> dict | None:
    parts = blood_pressure.split("/", maxsplit=1)
    if len(parts) != 2:
        return None

    components = []
    for value, code, display in (
        (parts[0], "8480-6", "Systolic blood pressure"),
        (parts[1], "8462-4", "Diastolic blood pressure"),
    ):
        try:
            numeric_value = float(value.strip())
        except ValueError:
            continue

        if not math.isfinite(numeric_value):
            continue

        components.append(
            {
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": code,
                            "display": display,
                        }
                    ],
                    "text": display,
                },
                "valueQuantity": {
                    "value": numeric_value,
                    "unit": "mmHg",
                    "system": "http://unitsofmeasure.org",
                    "code": "mm[Hg]",
                },
            }
        )

    if not components:
        return None

    bp_id = (
        f"{patient_id}-vital-{vital_sign_id}-bp"
        if vital_sign_id
        else f"{patient_id}-vital-{vital_index}"
    )

    observation = {
        "resourceType": "Observation",
        "id": bp_id,
        "status": "final",
        "category": [
            {
                "coding": [
                    {
                        "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                        "code": "vital-signs",
                        "display": "Vital Signs",
                    }
                ]
            }
        ],
        "subject": {"reference": f"Patient/{patient_id}"},
        "code": {
            "coding": [
                {
                    "system": "http://loinc.org",
                    "code": "85354-9",
                    "display": "Blood pressure panel",
                }
            ],
            "text": "Blood pressure",
        },
        "component": components,
    }

    if vital_date:
        observation["effectiveDateTime"] = vital_date

    return observation


def common_patient_to_fhir_observations(
    patient: CommonPatient,
) -> list[dict]:
    """
    Convert Concord lab observations and vital signs
    into FHIR R4 Observation resources.
    """

    observations = []
    patient_id = patient.concord_patient_id or patient.source_patient_id

    # -------------------------
    # Lab Observations
    # -------------------------
    for index, observation in enumerate(
        patient.observations,
        start=1,
    ):

        if not observation.test:
            continue

        fhir_observation = {
            "resourceType": "Observation",
            "id": (
                observation.observation_id
                or f"{patient_id}-observation-{index}"
            ),
            "status": "final",
            "subject": {
                "reference": (
                    f"Patient/{patient_id}"
                )
            },
            "code": {
                "text": observation.test
            },
        }

        if observation.code:
            coding = {
                "code": observation.code,
                "display": observation.test,
            }
            if observation.code in _SUPPORTED_LOINC_CODES:
                coding["system"] = "http://loinc.org"
            fhir_observation["code"]["coding"] = [coding]

        if observation.value is not None:
            fhir_observation["valueQuantity"] = {
                "value": observation.value
            }

            if observation.unit:
                fhir_observation["valueQuantity"]["unit"] = (
                    observation.unit
                )

        if observation.reference_range:
            fhir_observation["referenceRange"] = [
                {
                    "text": observation.reference_range
                }
            ]

        if observation.observation_date:
            fhir_observation["effectiveDateTime"] = (
                observation.observation_date.isoformat()
            )

        observations.append(fhir_observation)

    # -------------------------
    # Vital Signs
    # -------------------------
    vital_index = 1
    vital_suffix_map = {
        "heart_rate": "hr",
        "temperature": "temp",
        "respiratory_rate": "rr",
        "spo2": "spo2",
        "weight": "weight",
        "height": "height",
    }

    for vital in patient.vital_signs:
        if vital.blood_pressure:
            blood_pressure = _blood_pressure_observation(
                patient_id,
                vital_index,
                vital.blood_pressure,
                (
                    vital.vital_date.isoformat()
                    if vital.vital_date
                    else None
                ),
                vital_sign_id=vital.vital_sign_id,
            )
            if blood_pressure:
                observations.append(blood_pressure)
                vital_index += 1

        vital_values = {
            "heart_rate": (
                "Heart Rate",
                vital.heart_rate,
                "8867-4",
                "/min",
            ),
            "temperature": (
                "Body Temperature",
                vital.temperature,
                "8310-5",
                "Cel",
            ),
            "respiratory_rate": (
                "Respiratory Rate",
                vital.respiratory_rate,
                "9279-1",
                "/min",
            ),
            "spo2": (
                "Oxygen Saturation",
                vital.spo2,
                "2708-6",
                "%",
            ),
            "weight": (
                "Body Weight",
                vital.weight,
                "29463-7",
                vital.weight_unit or "kg",
            ),
            "height": (
                "Body Height",
                vital.height,
                "8302-2",
                vital.height_unit or "cm",
            ),
        }

        for field, (display, value, code, unit) in vital_values.items():

            if value is None or not math.isfinite(value):
                continue

            obs_id = (
                f"{patient_id}-vital-{vital.vital_sign_id}-{vital_suffix_map[field]}"
                if vital.vital_sign_id
                else f"{patient_id}-vital-{vital_index}"
            )

            fhir_observation = {
                "resourceType": "Observation",
                "id": obs_id,
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "subject": {
                    "reference": (
                        f"Patient/{patient_id}"
                    )
                },
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": code,
                            "display": display,
                        }
                    ],
                    "text": display,
                },
                "valueQuantity": {
                    "value": value,
                    "unit": unit,
                },
            }
            if field not in {"weight", "height"} or unit in {
                "/min",
                "Cel",
                "%",
                "kg",
                "cm",
            }:
                fhir_observation["valueQuantity"]["system"] = (
                    "http://unitsofmeasure.org"
                )
                fhir_observation["valueQuantity"]["code"] = unit

            if vital.vital_date:
                fhir_observation["effectiveDateTime"] = (
                    vital.vital_date.isoformat()
                )

            observations.append(fhir_observation)

            vital_index += 1

    return observations