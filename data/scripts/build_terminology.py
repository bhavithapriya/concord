import csv, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from terminology_catalog import CONDITIONS, MEDICATIONS, LABS, PROCEDURES

BASE = os.path.join(os.path.dirname(__file__), "..", "data", "terminology")

def write_icd10():
    path = os.path.join(BASE, "icd10", "icd10_codes.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["icd10_code", "canonical_name"])
        for icd10, snomed, name, variants in CONDITIONS:
            w.writerow([icd10, name])

def write_snomed():
    path = os.path.join(BASE, "snomed", "snomed_codes.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["snomed_code", "canonical_name", "icd10_equivalent"])
        for icd10, snomed, name, variants in CONDITIONS:
            w.writerow([snomed, name, icd10])
        for code, name in PROCEDURES:
            w.writerow([code, name, ""])

def write_rxnorm():
    path = os.path.join(BASE, "rxnorm", "rxnorm_codes.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["rxnorm_code", "medication_name", "typical_dose", "dose_unit", "route", "frequency"])
        for code, name, dose, unit, route, freq in MEDICATIONS:
            w.writerow([code, name, dose, unit, route, freq])

def write_loinc():
    path = os.path.join(BASE, "loinc", "loinc_codes.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["loinc_code", "lab_name", "unit_ucum", "reference_range"])
        for code, name, rng, unit, ref in LABS:
            w.writerow([code, name, unit, ref])

def write_ucum():
    path = os.path.join(BASE, "ucum", "ucum_codes.csv")
    units = sorted({unit for _, _, _, unit, _ in LABS} | {"mg", "mcg", "%"})
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ucum_unit", "description"])
        descriptions = {
            "%": "percent", "mg/dL": "milligrams per deciliter", "mIU/L": "milli-international units per liter",
            "g/dL": "grams per deciliter", "mmol/L": "millimoles per liter", "10*3/uL": "thousand cells per microliter",
            "mg": "milligrams", "mcg": "micrograms",
        }
        for u in units:
            w.writerow([u, descriptions.get(u, "")])

if __name__ == "__main__":
    write_icd10(); write_snomed(); write_rxnorm(); write_loinc(); write_ucum()
    print("Terminology reference tables written.")
