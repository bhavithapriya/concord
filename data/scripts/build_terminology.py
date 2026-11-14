import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from terminology_catalog import CONDITIONS, LABS, MEDICATIONS, PROCEDURES

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "terminology"))


def clean_value(value):
    return (value or "").strip()


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)


def preserve_existing_rows(path, header, rows):
    rows = [list(row) for row in rows]
    known_codes = {row[0] for row in rows}
    if not os.path.exists(path):
        return rows

    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.reader(f)
        existing_header = next(reader, None)
        if existing_header != header:
            raise ValueError(
                f"Unexpected header in {path}: {existing_header!r}"
            )

        for line_number, row in enumerate(reader, start=2):
            if not row or not any(clean_value(value) for value in row):
                continue
            if row == header:
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"Expected {len(header)} columns in {path} "
                    f"on line {line_number}, found {len(row)}"
                )

            row = [clean_value(value) for value in row]
            code = row[0]
            if code and code not in known_codes:
                rows.append(row)
                known_codes.add(code)

    return rows


def write_icd10():
    path = os.path.join(BASE, "icd10", "icd10_codes.csv")
    rows = [
        [clean_value(icd10), clean_value(name)]
        for icd10, _, name, _ in CONDITIONS
    ]
    rows = preserve_existing_rows(path, ["icd10_code", "canonical_name"], rows)
    write_csv(path, ["icd10_code", "canonical_name"], rows)


def write_snomed():
    path = os.path.join(BASE, "snomed", "snomed_codes.csv")
    rows = [
        [clean_value(snomed), clean_value(name), clean_value(icd10)]
        for icd10, snomed, name, _ in CONDITIONS
    ]
    rows.extend(
        [
            [clean_value(code), clean_value(name), ""]
            for code, name in PROCEDURES
        ]
    )
    write_csv(path, ["snomed_code", "canonical_name", "icd10_equivalent"], rows)


def write_rxnorm():
    path = os.path.join(BASE, "rxnorm", "rxnorm_codes.csv")
    rows = [
        [clean_value(code), clean_value(name), clean_value(dose), clean_value(unit), clean_value(route), clean_value(freq)]
        for code, name, dose, unit, route, freq in MEDICATIONS
    ]
    write_csv(
        path,
        ["rxnorm_code", "medication_name", "typical_dose", "dose_unit", "route", "frequency"],
        rows,
    )


def write_loinc():
    path = os.path.join(BASE, "loinc", "loinc_codes.csv")
    rows = [
        [clean_value(code), clean_value(name), clean_value(unit), clean_value(ref)]
        for code, name, _, unit, ref in LABS
    ]
    header = ["loinc_code", "lab_name", "unit_ucum", "reference_range"]
    rows = preserve_existing_rows(path, header, rows)
    write_csv(path, header, rows)


def write_ucum():
    path = os.path.join(BASE, "ucum", "ucum_codes.csv")
    units = sorted({clean_value(unit) for _, _, _, unit, _ in LABS} | {"mg", "mcg", "%"})
    descriptions = {
        "%": "percent",
        "mg/dL": "milligrams per deciliter",
        "mIU/L": "milli-international units per liter",
        "g/dL": "grams per deciliter",
        "mmol/L": "millimoles per liter",
        "10*3/uL": "thousand cells per microliter",
        "mg": "milligrams",
        "mcg": "micrograms",
    }
    rows = [[unit, descriptions.get(unit, "")] for unit in units]
    write_csv(path, ["ucum_unit", "description"], rows)


if __name__ == "__main__":
    write_icd10()
    write_snomed()
    write_rxnorm()
    write_loinc()
    write_ucum()
    print("Terminology reference tables written.")
