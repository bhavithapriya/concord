"""
Normalizes Hospital A (flat CSV) and Hospital B (nested JSON) into one
common flat schema — this is what gets handed to Karunya (AI matching)
and the backend/ingestion side. Ground truth is NOT part of this output.
"""
import csv, json, os

BASE = os.path.join(os.path.dirname(__file__), "..")
SYN = os.path.join(BASE, "synthetic")
PROCESSED = os.path.join(BASE, "processed")

COMMON_FIELDS = ["record_id", "source_hospital", "patient_source_id", "first_name", "last_name",
                  "middle_name", "dob_iso", "gender", "phone", "email", "street", "city", "postal_code",
                  "marital_status", "encounter_id", "encounter_type", "encounter_date",
                  "diagnosis_icd10", "diagnosis_description", "medication_rxnorm", "medication_name",
                  "lab_loinc", "lab_name", "lab_value", "lab_unit"]

def normalize_gender(g):
    g = (g or "").strip().lower()
    if g in ("m", "male"): return "M"
    if g in ("f", "female"): return "F"
    return ""

def normalize_date_a(d):
    # Hospital A dates come as DD/MM/YYYY or DD-Mon-YYYY (or blank)
    if not d:
        return ""
    for fmt in ("%d/%m/%Y", "%d-%b-%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(d, fmt).date().isoformat()
        except ValueError:
            continue
    return d  # leave as-is if unrecognized (flagged for review downstream)

def main():
    os.makedirs(PROCESSED, exist_ok=True)
    rows = []

    with open(os.path.join(SYN, "hospital_a.csv"), newline="", encoding="utf-8") as f:
        a_rows = list(csv.DictReader(f))
    for r in a_rows:
        rows.append({
            "record_id": f"A-{r['Encounter_ID']}", "source_hospital": "A",
            "patient_source_id": r["Patient_ID"], "first_name": r["First_Name"].strip(),
            "last_name": r["Last_Name"].strip(), "middle_name": r["Middle_Name"].strip(),
            "dob_iso": normalize_date_a(r["DOB"]), "gender": normalize_gender(r["Gender"]),
            "phone": r["Phone"], "email": r["Email"], "street": r["Address"], "city": "",
            "postal_code": r["Postal_Code"], "marital_status": r["Marital_Status"],
            "encounter_id": r["Encounter_ID"], "encounter_type": r["Encounter_Type"],
            "encounter_date": normalize_date_a(r["Encounter_Date"]),
            "diagnosis_icd10": r["Diagnosis_Code"], "diagnosis_description": r["Diagnosis_Description"],
            "medication_rxnorm": r["Medication_Code"], "medication_name": r["Medication"],
            "lab_loinc": r["Lab_Code"], "lab_name": r["Lab_Test"], "lab_value": r["Lab_Value"],
            "lab_unit": r["Lab_Unit"],
        })

    with open(os.path.join(SYN, "hospital_b.json"), encoding="utf-8") as f:
        b_data = json.load(f)
    for p in b_data:
        pt = p["patient"]
        cond_by_enc = {c["encounterId"]: c for c in p["conditions"]}
        med_by_enc = {m["encounterId"]: m for m in p["medications"]}
        obs_by_enc = {o["encounterId"]: o for o in p["observations"]}
        for enc in p["encounters"]:
            eid = enc["encounterId"]
            cond = cond_by_enc.get(eid, {})
            med = med_by_enc.get(eid, {})
            obs = obs_by_enc.get(eid, {})
            rows.append({
                "record_id": f"B-{eid}", "source_hospital": "B",
                "patient_source_id": p["MRN"], "first_name": pt["firstName"].strip(),
                "last_name": pt["lastName"].strip(), "middle_name": pt.get("middleInitial", "").strip(),
                "dob_iso": pt["birthDate"], "gender": normalize_gender(pt["sex"]),
                "phone": pt["contact"]["phoneNumber"], "email": pt["contact"]["emailAddress"],
                "street": pt["location"]["street"], "city": pt["location"]["city"],
                "postal_code": pt["location"]["postalCode"], "marital_status": pt["maritalStatus"],
                "encounter_id": eid, "encounter_type": enc["type"], "encounter_date": enc["date"],
                "diagnosis_icd10": cond.get("icd10", ""), "diagnosis_description": cond.get("description", ""),
                "medication_rxnorm": med.get("rxnormCode", ""), "medication_name": med.get("name", ""),
                "lab_loinc": obs.get("loincCode", ""), "lab_name": obs.get("name", ""),
                "lab_value": obs.get("value", ""), "lab_unit": obs.get("unit", ""),
            })

    with open(os.path.join(PROCESSED, "normalized_records.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COMMON_FIELDS)
        w.writeheader()
        w.writerows(rows)

    print(f"Normalized {len(rows)} records ({len(a_rows)} from A, "
          f"{sum(len(p['encounters']) for p in b_data)} from B) -> data/processed/normalized_records.csv")

if __name__ == "__main__":
    main()
