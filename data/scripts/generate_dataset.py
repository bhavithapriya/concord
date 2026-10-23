"""
CONCORD Dataset v1 generator — Jhansi's part.
Implements the workflow from the Work Specification doc:
  1. 600 master synthetic identities
  2. 300 shared, 100 A-only, 100 B-only
  3. Hospital A -> flat CSV, Hospital B -> nested JSON
  4. Controlled variations (names, dates, gender labels, field names, terminology)
  5. ~30 hard negatives among A-only/B-only
  6. Multiple clinical events per patient
  7. Separate ground-truth file (never fed to runtime AI)
"""
import csv, json, os, random, sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from terminology_catalog import CONDITIONS, MEDICATIONS, LABS, PROCEDURES, ALLERGIES

random.seed(42)  # reproducible dataset

from faker import Faker
fake = Faker("en_IN")
Faker.seed(42)

BASE = os.path.join(os.path.dirname(__file__), "..")
SYN = os.path.join(BASE,  "synthetic")
GT = os.path.join(BASE, "ground_truth")

N_MASTER = 600
N_SHARED = 360
N_A_ONLY = 120
N_B_ONLY = 120
N_HARD_NEGATIVES = 36

CASE_TARGETS = {"Easy": 120, "Moderate": 108, "Difficult": 72, "Ambiguous": 60}  # sums to 360


# ---------- helpers: identity generation ----------

def random_dob():
    start = date(1945, 1, 1)
    end = date(2005, 12, 31)
    delta = (end - start).days
    return start + timedelta(days=random.randint(0, delta))

def gen_master_identity(idx):
    gender = random.choice(["M", "F"])
    first = fake.first_name_male() if gender == "M" else fake.first_name_female()
    last = fake.last_name()
    middle = fake.first_name()[0]  # middle initial source
    return {
        "master_id": f"MP-{idx:04d}",
        "first_name": first,
        "last_name": last,
        "middle_name": middle,
        "dob": random_dob(),
        "gender": gender,
        "phone": fake.msisdn()[-10:],
        "email": f"{first.lower()}.{last.lower()}{random.randint(1,999)}@example.com",
        "street": fake.street_address(),
        "city": fake.city(),
        "postal_code": fake.postcode(),
        "marital_status": random.choice(["Single", "Married", "Divorced", "Widowed"]),
        "conditions": random.sample(range(len(CONDITIONS)), k=random.randint(1, 2)),
    }


# ---------- helpers: controlled variation ----------

def vary_name_a(identity, case_type):
    """Hospital A name rendering."""
    f, l, m = identity["first_name"], identity["last_name"], identity["middle_name"]
    if case_type == "Easy":
        return f, l, m
    if case_type == "Moderate":
        return f, l + " ", m  # trailing space quirk
    if case_type == "Difficult":
        return f.upper(), l, ""  # caps, dropped middle name
    if case_type == "Ambiguous":
        return f[:-1] + random.choice("aeiou"), l, ""  # typo'd first name
    return f, l, m

def vary_name_b(identity, case_type):
    f, l, m = identity["first_name"], identity["last_name"], identity["middle_name"]
    if case_type == "Easy":
        return f, l, m
    if case_type == "Moderate":
        return f, l, m + "."  # initial-only middle
    if case_type == "Difficult":
        return f.lower(), l.lower(), m
    if case_type == "Ambiguous":
        return f, l, ""  # missing evidence
    return f, l, m

def dob_format_a(d, case_type):
    if case_type in ("Easy", "Moderate"):
        return d.strftime("%d/%m/%Y")
    if case_type == "Difficult":
        return d.strftime("%d-%b-%Y")
    if case_type == "Ambiguous":
        return ""  # missing DOB -> conflicting/insufficient evidence
    return d.strftime("%d/%m/%Y")

def dob_format_b(d, case_type):
    if case_type == "Ambiguous":
        # swapped day/month -> looks like a plausible but conflicting DOB
        try:
            return d.replace(day=min(d.day, 12), month=max(1, d.day % 12 or 1)).isoformat()
        except ValueError:
            return d.isoformat()
    return d.isoformat()  # YYYY-MM-DD

def gender_label_a(g, case_type):
    return g  # legacy CSV keeps short code
def gender_label_b(g, case_type):
    if case_type in ("Moderate", "Difficult"):
        return "Female" if g == "F" else "Male"
    return g

def condition_variant(idx, use_canonical):
    icd10, snomed, name, variants = CONDITIONS[idx]
    label = name if use_canonical else random.choice(variants)
    return icd10, snomed, label


# ---------- clinical event generation ----------

def gen_encounter_row_a(patient_id, identity, case_type, enc_num, enc_id_prefix):
    cond_idx = identity["conditions"][enc_num % len(identity["conditions"])]
    icd10, snomed, dx_label = condition_variant(cond_idx, use_canonical=(case_type == "Easy"))
    med = random.choice(MEDICATIONS)
    lab_code, lab_name, lab_range, lab_unit, ref_range = random.choice(LABS)
    enc_date = fake.date_between(start_date="-2y", end_date="today")
    fn, ln, mn = vary_name_a(identity, case_type)
    proc = random.choice(PROCEDURES) if random.random() < 0.3 else ("", "")
    allergy = random.choice(ALLERGIES) if enc_num == 0 and random.random() < 0.4 else ("", "", "")

    return {
        "Patient_ID": patient_id, "First_Name": fn, "Last_Name": ln, "Middle_Name": mn,
        "DOB": dob_format_a(identity["dob"], case_type), "Gender": gender_label_a(identity["gender"], case_type),
        "Phone": identity["phone"] if case_type != "Ambiguous" else "",
        "Email": identity["email"], "Address": identity["street"], "Postal_Code": identity["postal_code"],
        "Marital_Status": identity["marital_status"],
        "Encounter_ID": f"{enc_id_prefix}-E{enc_num+1}", "Encounter_Type": random.choice(["Outpatient", "Inpatient", "Emergency"]),
        "Encounter_Date": enc_date.strftime("%d/%m/%Y"), "Encounter_Reason": dx_label,
        "Encounter_Status": "Completed",
        "Diagnosis": dx_label, "Diagnosis_Code": icd10, "Diagnosis_Description": dx_label,
        "Diagnosis_Status": "Active", "Diagnosis_Onset_Date": enc_date.strftime("%d/%m/%Y"),
        "Medication": med[1], "Medication_Code": med[0], "Dose": med[2], "Dose_Unit": med[3],
        "Route": med[4], "Frequency": med[5], "Medication_Status": "Active",
        "Lab_Test": lab_name, "Lab_Code": lab_code, "Lab_Value": round(random.uniform(*lab_range), 1),
        "Lab_Unit": lab_unit, "Reference_Range": ref_range, "Lab_Date": enc_date.strftime("%d/%m/%Y"),
        "Blood_Pressure": f"{random.randint(105,150)}/{random.randint(65,95)}",
        "Heart_Rate": random.randint(60, 100), "Temperature": round(random.uniform(36.5, 37.5), 1),
        "Respiratory_Rate": random.randint(12, 20), "SpO2": random.randint(94, 100),
        "Weight": round(random.uniform(45, 95), 1), "Height": round(random.uniform(150, 185), 1),
        "Vital_Date": enc_date.strftime("%d/%m/%Y"),
        "Procedure": proc[1], "Procedure_Code": proc[0], "Procedure_Date": enc_date.strftime("%d/%m/%Y") if proc[1] else "",
        "Procedure_Status": "Completed" if proc[1] else "",
        "Allergen": allergy[0], "Reaction": allergy[1], "Severity": allergy[2],
        "Allergy_Status": "Active" if allergy[0] else "",
    }

def gen_patient_json_b(patient_id, identity, case_type, n_encounters):
    fn, ln, mn = vary_name_b(identity, case_type)
    patient = {
        "MRN": patient_id,
        "patient": {
            "firstName": fn, "lastName": ln, "middleInitial": mn,
            "birthDate": dob_format_b(identity["dob"], case_type),
            "sex": gender_label_b(identity["gender"], case_type),
            "contact": {"phoneNumber": identity["phone"], "emailAddress": identity["email"]},
            "location": {"street": identity["street"], "city": identity["city"], "postalCode": identity["postal_code"]},
            "maritalStatus": identity["marital_status"],
        },
        "encounters": [], "conditions": [], "medications": [], "observations": [],
        "vitals": [], "procedures": [], "allergies": [],
    }
    for i in range(n_encounters):
        cond_idx = identity["conditions"][i % len(identity["conditions"])]
        icd10, snomed, dx_label = condition_variant(cond_idx, use_canonical=(case_type == "Easy"))
        med = random.choice(MEDICATIONS)
        lab_code, lab_name, lab_range, lab_unit, ref_range = random.choice(LABS)
        enc_date = fake.date_between(start_date="-2y", end_date="today").isoformat()
        enc_id = f"{patient_id}-E{i+1}"

        patient["encounters"].append({"encounterId": enc_id, "type": random.choice(["Outpatient", "Inpatient", "Emergency"]),
                                       "date": enc_date, "reason": dx_label, "status": "Completed"})
        patient["conditions"].append({"encounterId": enc_id, "code": snomed.strip(), "icd10": icd10, "description": dx_label,
                                       "status": "Active", "onsetDate": enc_date})
        patient["medications"].append({"encounterId": enc_id, "name": med[1], "rxnormCode": med[0], "dose": med[2],
                                        "doseUnit": med[3], "route": med[4], "frequency": med[5], "status": "Active"})
        patient["observations"].append({"encounterId": enc_id, "loincCode": lab_code, "name": lab_name,
                                         "value": round(random.uniform(*lab_range), 1), "unit": lab_unit,
                                         "referenceRange": ref_range, "date": enc_date})
        patient["vitals"].append({"encounterId": enc_id, "bloodPressure": f"{random.randint(105,150)}/{random.randint(65,95)}",
                                   "heartRate": random.randint(60, 100), "temperature": round(random.uniform(36.5, 37.5), 1),
                                   "respiratoryRate": random.randint(12, 20), "spo2": random.randint(94, 100),
                                   "weightKg": round(random.uniform(45, 95), 1), "heightCm": round(random.uniform(150, 185), 1),
                                   "date": enc_date})
        if random.random() < 0.3:
            proc = random.choice(PROCEDURES)
            patient["procedures"].append({"encounterId": enc_id, "code": proc[0], "name": proc[1],
                                           "date": enc_date, "status": "Completed"})
    if random.random() < 0.4:
        allergy = random.choice(ALLERGIES)
        patient["allergies"].append({"allergen": allergy[0], "reaction": allergy[1], "severity": allergy[2], "status": "Active"})
    return patient


# ---------- main generation ----------

def main():
    master = [gen_master_identity(i + 1) for i in range(N_MASTER)]
    random.shuffle(master)

    shared = master[:N_SHARED]
    a_only = master[N_SHARED:N_SHARED + N_A_ONLY]
    b_only = master[N_SHARED + N_A_ONLY:N_SHARED + N_A_ONLY + N_B_ONLY]

    # assign case types to shared patients
    case_pool = []
    for ct, n in CASE_TARGETS.items():
        case_pool += [ct] * n
    random.shuffle(case_pool)
    for identity, ct in zip(shared, case_pool):
        identity["case_type"] = ct

    hospital_a_rows = []
    hospital_b_patients = []
    ground_truth_rows = []

    # --- shared patients: appear in both hospitals ---
    for i, identity in enumerate(shared):
        a_id = f"HOSP-A-{i+1:03d}"
        b_id = f"HOSP-B-{i+201:03d}"
        n_enc = random.randint(1, 3)
        for e in range(n_enc):
            hospital_a_rows.append(gen_encounter_row_a(a_id, identity, identity["case_type"], e, a_id))
        hospital_b_patients.append(gen_patient_json_b(b_id, identity, identity["case_type"], n_enc))
        gt = "REVIEW" if identity["case_type"] == "Ambiguous" else "MATCH"
        ground_truth_rows.append([a_id, b_id, gt, identity["case_type"]])

    # --- hard negatives: pair up A-only and B-only with similar-but-different identity ---
    hn_a = a_only[:N_HARD_NEGATIVES]
    hn_b = b_only[:N_HARD_NEGATIVES]
    a_start_idx = N_SHARED  # continue numbering after shared
    b_start_idx = N_SHARED + 200  # HOSP-B ids continue from 501 range to avoid collision -> use offset
    for i, (ident_a, ident_b) in enumerate(zip(hn_a, hn_b)):
        a_id = f"HOSP-A-{N_SHARED + i + 1:03d}"
        b_id = f"HOSP-B-{N_SHARED + 201 + i:03d}"
        # make B's name deliberately similar to A's (share last name), but keep different DOB/identity
        ident_b_display = dict(ident_b)
        ident_b_display["first_name"] = ident_a["first_name"]
        ident_b_display["last_name"] = ident_a["last_name"]
        n_enc_a = random.randint(1, 2)
        n_enc_b = random.randint(1, 2)
        for e in range(n_enc_a):
            hospital_a_rows.append(gen_encounter_row_a(a_id, ident_a, "Easy", e, a_id))
        hospital_b_patients.append(gen_patient_json_b(b_id, ident_b_display, "Easy", n_enc_b))
        ground_truth_rows.append([a_id, b_id, "NON_MATCH", "Similar Name"])

    # --- remaining plain A-only ---
    rest_a_only = a_only[N_HARD_NEGATIVES:]
    for i, identity in enumerate(rest_a_only):
        a_id = f"HOSP-A-{N_SHARED + N_HARD_NEGATIVES + i + 1:03d}"
        n_enc = random.randint(1, 3)
        for e in range(n_enc):
            hospital_a_rows.append(gen_encounter_row_a(a_id, identity, "Easy", e, a_id))
        ground_truth_rows.append([a_id, "", "UNMATCHED", "A-only"])

    # --- remaining plain B-only ---
    rest_b_only = b_only[N_HARD_NEGATIVES:]
    for i, identity in enumerate(rest_b_only):
        b_id = f"HOSP-B-{N_SHARED + 201 + N_HARD_NEGATIVES + i:03d}"
        n_enc = random.randint(1, 3)
        hospital_b_patients.append(gen_patient_json_b(b_id, identity, "Easy", n_enc))
        ground_truth_rows.append(["", b_id, "UNMATCHED", "B-only"])

    # ---------- write outputs ----------
    os.makedirs(SYN, exist_ok=True)
    os.makedirs(GT, exist_ok=True)

    # master_patients.csv
    with open(os.path.join(SYN, "master_patients.csv"), "w", newline="", encoding="utf-8") as f:
        fields = ["master_id", "first_name", "last_name", "middle_name", "dob", "gender",
                   "phone", "email", "street", "city", "postal_code", "marital_status"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for m in master:
            row = dict(m); row["dob"] = m["dob"].isoformat()
            w.writerow(row)

    # hospital_a.csv
    a_fields = ["Patient_ID","First_Name","Last_Name","Middle_Name","DOB","Gender","Phone","Email","Address",
                "Postal_Code","Marital_Status","Encounter_ID","Encounter_Type","Encounter_Date","Encounter_Reason",
                "Encounter_Status","Diagnosis","Diagnosis_Code","Diagnosis_Description","Diagnosis_Status",
                "Diagnosis_Onset_Date","Medication","Medication_Code","Dose","Dose_Unit","Route","Frequency",
                "Medication_Status","Lab_Test","Lab_Code","Lab_Value","Lab_Unit","Reference_Range","Lab_Date",
                "Blood_Pressure","Heart_Rate","Temperature","Respiratory_Rate","SpO2","Weight","Height","Vital_Date",
                "Procedure","Procedure_Code","Procedure_Date","Procedure_Status","Allergen","Reaction","Severity",
                "Allergy_Status"]
    with open(os.path.join(SYN, "hospital_a.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=a_fields)
        w.writeheader()
        w.writerows(hospital_a_rows)

    # hospital_b.json
    with open(os.path.join(SYN, "hospital_b.json"), "w", encoding="utf-8") as f:
        json.dump(hospital_b_patients, f, indent=2)

    # ground_truth.csv
    with open(os.path.join(GT, "ground_truth.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["hospital_a_patient_id", "hospital_b_patient_id", "ground_truth", "case_type"])
        w.writerows(ground_truth_rows)

    # ---------- report ----------
    print("=== Generation report ===")
    print("Master identities:", len(master))
    print("Shared:", len(shared), " A-only:", len(a_only), " B-only:", len(b_only))
    print("Hospital A patients (unique IDs):", len({r['Patient_ID'] for r in hospital_a_rows}))
    print("Hospital A rows (encounters):", len(hospital_a_rows))
    print("Hospital B patients:", len(hospital_b_patients))
    print("Ground truth rows:", len(ground_truth_rows))
    from collections import Counter
    print("Ground truth breakdown:", Counter(r[2] for r in ground_truth_rows))
    print("Case type breakdown (shared only):", Counter(i["case_type"] for i in shared))

if __name__ == "__main__":
    main()
