IDENTITY_FIELDS = [
    "first_name",
    "last_name",
    "middle_name",
    "date_of_birth",
    "gender",
    "phone",
    "email",
    "address",
    "postal_code",
]

def normalize_name(value):
    if value is None:
        return None

    return str(value).strip().lower().replace(".", "").replace(" ", "")


def normalize_gender(value):
    if value is None:
        return None

    value = str(value).strip().lower()

    gender_map = {
        "m": "male",
        "male": "male",
        "man": "male",

        "f": "female",
        "female": "female",
        "woman": "female",
    }

    return gender_map.get(value, value)


def normalize_phone(value):
    if value is None:
        return None

    digits = "".join(
        character for character in str(value)
        if character.isdigit()
    )

    # Remove leading zeros used only for formatting.
    digits = digits.lstrip("0")

    return digits


def normalize_postal_code(value):
    if value is None:
        return None

    digits = "".join(
        character for character in str(value)
        if character.isdigit()
    )

    # Remove formatting zeros from the beginning.
    return digits.lstrip("0")


def normalize_text(value):
    if value is None:
        return None

    return " ".join(
        str(value).strip().lower().split()
    )


def normalize_value(field, value):
    if value is None:
        return None

    if field in ["first_name", "last_name", "middle_name"]:
        return normalize_name(value)

    if field == "gender":
        return normalize_gender(value)

    if field == "phone":
        return normalize_phone(value)

    if field == "postal_code":
        return normalize_postal_code(value)

    if field in ["email", "address"]:
        return normalize_text(value)

    return value


def identity_resolution_node(state):
    patient_a = state["patient_a"]
    patient_b = state["patient_b"]

    comparison = {}

    for field in IDENTITY_FIELDS:
        value_a = patient_a.get(field)
        value_b = patient_b.get(field)

        # Missing values are unknown, not mismatches.
        if value_a is None or value_b is None:
            comparison[field] = {
                "patient_a": value_a,
                "patient_b": value_b,
                "match": None,
            }
            continue

        normalized_a = normalize_value(field, value_a)
        normalized_b = normalize_value(field, value_b)

        comparison[field] = {
            "patient_a": value_a,
            "patient_b": value_b,
            "match": normalized_a == normalized_b,
        }

    return {
        **state,
        "comparison": comparison,
    }