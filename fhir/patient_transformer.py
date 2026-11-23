from app.schemas.common_patient import CommonPatient


CONCORD_IDENTIFIER_SYSTEM = (
    "https://concord.health/identifiers/patient"
)

SOURCE_IDENTIFIER_SYSTEMS = {
    "hospital a": (
        "https://concord.health/identifiers/source/hospital-a"
    ),
    "hospital b": (
        "https://concord.health/identifiers/source/hospital-b"
    ),
}


def normalize_source_system(source_system: str) -> str:
    """
    Normalize hospital source system name by handling casing,
    underscores, hyphens, and whitespace variations.
    """
    cleaned = source_system.strip().lower().replace("_", " ").replace("-", " ")
    return " ".join(cleaned.split())


def common_patient_to_fhir(
    patient: CommonPatient,
    source_identifiers: list[dict] | None = None,
) -> dict:
    """
    Convert Concord CommonPatient into a FHIR R4 Patient resource.

    Preserves:
    1. Concord canonical patient identifier.
    2. Original hospital patient identifiers.
    """

    concord_id = (
        patient.concord_patient_id
        or patient.source_patient_id
    )

    # Canonical Concord identifier
    identifiers = [
        {
            "system": CONCORD_IDENTIFIER_SYSTEM,
            "value": concord_id,
        }
    ]

    # Add all associated hospital identifiers
    for source in source_identifiers or []:

        source_system = normalize_source_system(source["source_system"])

        identifier_system = SOURCE_IDENTIFIER_SYSTEMS.get(
            source_system
        )

        if not identifier_system:
            raise ValueError(
                f"Unsupported source system: "
                f"{source['source_system']}"
            )

        identifiers.append({
            "system": identifier_system,
            "value": source["source_patient_id"],
        })

    fhir_patient = {
        "resourceType": "Patient",
        "id": concord_id,
        "identifier": identifiers,
        "name": [
            {
                "family": patient.last_name,
                "given": [patient.first_name],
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

    # Add middle name
    if patient.middle_name:
        fhir_patient["name"][0]["given"].append(
            patient.middle_name
        )

    # Add date of birth
    if patient.date_of_birth:
        fhir_patient["birthDate"] = (
            patient.date_of_birth.isoformat()
        )

    # Add phone and email
    telecom = []

    if patient.phone:
        telecom.append({
            "system": "phone",
            "value": patient.phone,
        })

    if patient.email:
        telecom.append({
            "system": "email",
            "value": patient.email,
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