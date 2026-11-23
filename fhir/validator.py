def validate_fhir_resource(resource: dict) -> tuple[bool, list[str]]:
    """
    Basic structural validation for Concord FHIR R4 resources.
    """

    errors = []

    resource_type = resource.get("resourceType")

    if not resource_type:
        errors.append("resourceType is required")
        return False, errors

    if not resource.get("id"):
        errors.append(f"{resource_type} id is required")

    if resource_type == "Patient":
        if not resource.get("name"):
            errors.append("Patient name is required")

    elif resource_type == "Encounter":
        if not resource.get("status"):
            errors.append("Encounter status is required")

        if not resource.get("class"):
            errors.append("Encounter class is required")

        if not resource.get("subject"):
            errors.append("Encounter subject is required")

    elif resource_type == "Condition":
        if not resource.get("subject"):
            errors.append("Condition subject is required")

        if not resource.get("code"):
            errors.append("Condition code is required")

    elif resource_type == "Observation":
        if not resource.get("status"):
            errors.append("Observation status is required")

        if not resource.get("subject"):
            errors.append("Observation subject is required")

        if not resource.get("code"):
            errors.append("Observation code is required")

    elif resource_type == "MedicationRequest":
        if not resource.get("status"):
            errors.append("MedicationRequest status is required")

        if not resource.get("intent"):
            errors.append("MedicationRequest intent is required")

        if not resource.get("subject"):
            errors.append("MedicationRequest subject is required")

        if not resource.get("medicationCodeableConcept"):
            errors.append(
                "MedicationRequest medication is required"
            )

    elif resource_type == "Procedure":
        if not resource.get("status"):
            errors.append("Procedure status is required")

        if not resource.get("subject"):
            errors.append("Procedure subject is required")

        if not resource.get("code"):
            errors.append("Procedure code is required")

    elif resource_type == "AllergyIntolerance":
        if not resource.get("patient"):
            errors.append(
                "AllergyIntolerance patient is required"
            )

        if not resource.get("code"):
            errors.append(
                "AllergyIntolerance code is required"
            )

    elif resource_type == "Bundle":
        if not resource.get("type"):
            errors.append("Bundle type is required")

        if not resource.get("entry"):
            errors.append("Bundle entry is required")

    else:
        errors.append(
            f"Unsupported FHIR resource type: {resource_type}"
        )

    return len(errors) == 0, errors


def validate_fhir_patient(
    patient: dict,
) -> tuple[bool, list[str]]:
    """
    Backward-compatible Patient validation.
    """

    return validate_fhir_resource(patient)


def validate_fhir_bundle(
    bundle: dict,
) -> tuple[bool, list[str]]:
    """
    Validate a Concord FHIR R4 Bundle.
    """

    errors = []

    if bundle.get("resourceType") != "Bundle":
        errors.append("resourceType must be Bundle")

    bundle_type = bundle.get("type")
    if not bundle_type:
        errors.append("Bundle type is required")

    if not bundle.get("entry"):
        errors.append("Bundle entry is required")
        return False, errors

    is_transaction = bundle_type in {"transaction", "batch"}

    for index, entry in enumerate(bundle["entry"]):

        if not entry.get("resource"):
            errors.append(
                f"Bundle entry {index} must contain a resource"
            )
            continue

        resource = entry["resource"]

        is_valid, resource_errors = validate_fhir_resource(
            resource
        )

        for error in resource_errors:
            errors.append(
                f"Entry {index}: {error}"
            )

        if is_transaction:
            request = entry.get("request")
            if not request:
                errors.append(
                    f"Entry {index}: request is required for transaction Bundle"
                )
            else:
                method = request.get("method")
                if not method:
                    errors.append(
                        f"Entry {index}: request.method is required"
                    )
                elif method not in {
                    "GET",
                    "POST",
                    "PUT",
                    "DELETE",
                    "PATCH",
                    "HEAD",
                }:
                    errors.append(
                        f"Entry {index}: invalid request.method '{method}'"
                    )

                url = request.get("url")
                if not url or not str(url).strip():
                    errors.append(
                        f"Entry {index}: request.url is required"
                    )

    return len(errors) == 0, errors