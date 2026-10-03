from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_observations(
    patient: CommonPatient,
) -> list[dict]:
    """
    Convert Concord lab observations and vital signs
    into FHIR R4 Observation resources.
    """

    observations = []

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
                f"{patient.concord_patient_id}"
                f"-observation-{index}"
            ),
            "status": "final",
            "subject": {
                "reference": (
                    f"Patient/"
                    f"{patient.concord_patient_id or patient.source_patient_id}"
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

            if value is None:
                continue

            fhir_observation = {
                "resourceType": "Observation",
                "id": (
                    f"{patient.concord_patient_id}"
                    f"-vital-{vital_index}"
                ),
                "status": "final",
                "category": [
                    {
                        "coding": [
                            {
                                "code": "vital-signs",
                                "display": "Vital Signs",
                            }
                        ]
                    }
                ],
                "subject": {
                    "reference": (
                        f"Patient/"
                        f"{patient.concord_patient_id or patient.source_patient_id}"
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
                    "value": value
                },
            }

            if vital.vital_date:
                fhir_observation["effectiveDateTime"] = (
                    vital.vital_date.isoformat()
                )

            observations.append(fhir_observation)

            vital_index += 1

    return observations