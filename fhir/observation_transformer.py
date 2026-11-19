import math

from backend.app.schemas.common_patient import CommonPatient


def _blood_pressure_observation(
    patient_id: str,
    vital_index: int,
    blood_pressure: str,
    vital_date: str | None,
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

    observation = {
        "resourceType": "Observation",
        "id": f"{patient_id}-vital-{vital_index}",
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
                f"{patient_id}"
                f"-observation-{index}"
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
            fhir_observation["code"]["coding"] = [
                {
                    "system": "http://loinc.org",
                    "code": observation.code,
                    "display": observation.test,
                }
            ]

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
            )
            if blood_pressure:
                observations.append(blood_pressure)
                vital_index += 1

        vital_values = {
            "heart_rate": (
                "Heart Rate",
                vital.heart_rate,
                "8867-4",
            ),
            "temperature": (
                "Body Temperature",
                vital.temperature,
                "8310-5",
            ),
            "respiratory_rate": (
                "Respiratory Rate",
                vital.respiratory_rate,
                "9279-1",
            ),
            "spo2": (
                "Oxygen Saturation",
                vital.spo2,
                "2708-6",
            ),
            "weight": (
                "Body Weight",
                vital.weight,
                "29463-7",
            ),
            "height": (
                "Body Height",
                vital.height,
                "8302-2",
            ),
        }

        for field, (display, value, code) in vital_values.items():

            if value is None or not math.isfinite(value):
                continue

            fhir_observation = {
                "resourceType": "Observation",
                "id": (
                    f"{patient_id}"
                    f"-vital-{vital_index}"
                ),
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
                    "unit": {
                        "heart_rate": "/min",
                        "temperature": "Cel",
                        "respiratory_rate": "/min",
                        "spo2": "%",
                        "weight": "kg",
                        "height": "cm",
                    }[field],
                    "system": "http://unitsofmeasure.org",
                    "code": {
                        "heart_rate": "/min",
                        "temperature": "Cel",
                        "respiratory_rate": "/min",
                        "spo2": "%",
                        "weight": "kg",
                        "height": "cm",
                    }[field],
                },
            }

            if vital.vital_date:
                fhir_observation["effectiveDateTime"] = (
                    vital.vital_date.isoformat()
                )

            observations.append(fhir_observation)

            vital_index += 1

    return observations