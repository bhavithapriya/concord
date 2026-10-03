from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir(patient: CommonPatient) -> dict:
    """
    Convert Concord CommonPatient into a FHIR R4 Patient resource.
    """

    fhir_patient = {
    "resourceType": "Patient",
    "id": patient.concord_patient_id or patient.source_patient_id,
    "name": [
        {
            "family": patient.last_name,
            "given": [patient.first_name]
        }
    ],
    "gender": {
        "m": "male",
        "f": "female",
        "male": "male",
        "female": "female",
        "other": "other",
        "unknown": "unknown",
    }.get(
        patient.gender.strip().lower(),
        "unknown",
    ),
}

    # Add middle name when available
    if patient.middle_name:
        fhir_patient["name"][0]["given"].append(
            patient.middle_name
        )

    # Add date of birth
    if patient.date_of_birth:
        fhir_patient["birthDate"] = patient.date_of_birth.isoformat()

    # Add phone/email
    telecom = []

    if patient.phone:
        telecom.append({
            "system": "phone",
            "value": patient.phone
        })

    if patient.email:
        telecom.append({
            "system": "email",
            "value": patient.email
        })

    if telecom:
        fhir_patient["telecom"] = telecom

    # Add address
    if patient.address or patient.postal_code:
        address = {}

        if patient.address:
            address["text"] = patient.address

        if patient.postal_code:
            address["postalCode"] = patient.postal_code

        fhir_patient["address"] = [address]

    return fhir_patient