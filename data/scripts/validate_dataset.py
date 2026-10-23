import csv, json, os, sys
from collections import Counter

BASE = os.path.join(os.path.dirname(__file__), "..")
SYN = os.path.join(BASE, "synthetic")
GT = os.path.join(BASE, "ground_truth")

def check(label, condition):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}")
    return condition

def main():
    with open(os.path.join(SYN, "master_patients.csv"), newline="", encoding="utf-8") as f:
        master = list(csv.DictReader(f))
    with open(os.path.join(SYN, "hospital_a.csv"), newline="", encoding="utf-8") as f:
        a_rows = list(csv.DictReader(f))
    with open(os.path.join(SYN, "hospital_b.json"), encoding="utf-8") as f:
        b_data = json.load(f)
    with open(os.path.join(GT, "ground_truth.csv"), newline="", encoding="utf-8") as f:
        gt = list(csv.DictReader(f))

    a_ids = {r["Patient_ID"] for r in a_rows}
    b_ids = {p["MRN"] for p in b_data}

    all_pass = True
    all_pass &= check("600 master synthetic identities", len(master) == 600)
    all_pass &= check("480 Hospital A patients", len(a_ids) == 480)
    all_pass &= check("480 Hospital B patients", len(b_ids) == 480)

    matches = [r for r in gt if r["ground_truth"] == "MATCH"]
    reviews = [r for r in gt if r["ground_truth"] == "REVIEW"]
    shared_total = len(matches) + len(reviews)
    all_pass &= check("360 shared identities (MATCH+REVIEW in ground truth)", shared_total == 360)

    a_only = [r for r in gt if r["case_type"] == "A-only"]
    b_only = [r for r in gt if r["case_type"] == "B-only"]
    hard_neg = [r for r in gt if r["ground_truth"] == "NON_MATCH"]
    all_pass &= check("120 A-only identities including hard negatives", len(a_only) + len(hard_neg) == 120)
    all_pass &= check("120 B-only identities including hard negatives", len(b_only) + len(hard_neg) == 120)
    all_pass &= check("36 hard negatives present", len(hard_neg) == 36)

    # every A id in ground truth actually exists in hospital_a.csv
    gt_a_ids = {r["hospital_a_patient_id"] for r in gt if r["hospital_a_patient_id"]}
    gt_b_ids = {r["hospital_b_patient_id"] for r in gt if r["hospital_b_patient_id"]}
    all_pass &= check("All ground-truth Hospital A IDs exist in hospital_a.csv", gt_a_ids <= a_ids)
    all_pass &= check("All ground-truth Hospital B IDs exist in hospital_b.json", gt_b_ids <= b_ids)
    all_pass &= check("Hospital A record count == unique A ids in ground truth", len(a_ids) == len(gt_a_ids))
    all_pass &= check("Hospital B record count == unique B ids in ground truth", len(b_ids) == len(gt_b_ids))

    # schema checks
    required_a_fields = {"Patient_ID","First_Name","Last_Name","DOB","Gender","Diagnosis","Diagnosis_Code","Medication","Lab_Test"}
    all_pass &= check("Hospital A CSV has required MVP fields", required_a_fields <= set(a_rows[0].keys()))
    sample_b = b_data[0]
    required_b_keys = {"MRN","patient","encounters","conditions","medications","observations"}
    all_pass &= check("Hospital B JSON has required nested structure", required_b_keys <= set(sample_b.keys()))

    # ground truth never mixed into synthetic/ folder
    all_pass &= check("Ground truth file kept outside data/synthetic/",
                       not os.path.exists(os.path.join(SYN, "ground_truth.csv")))

    # case-type distribution
    ct_counts = Counter(r["case_type"] for r in matches + reviews)
    all_pass &= check("Case-type distribution matches target (Easy120/Moderate108/Difficult72/Ambiguous60)",
                       ct_counts == Counter({"Easy":120, "Moderate":108, "Difficult":72, "Ambiguous":60}))

    print()
    print("Ground truth label breakdown:", Counter(r["ground_truth"] for r in gt))
    print("Total ground truth rows:", len(gt))
    print()
    print("=== OVERALL:", "ALL CHECKS PASSED" if all_pass else "SOME CHECKS FAILED", "===")
    return all_pass

if __name__ == "__main__":
    sys.exit(0 if main() else 1)
