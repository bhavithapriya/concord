import csv, json, os
from collections import Counter

BASE = os.path.join(os.path.dirname(__file__), "..")
SYN = os.path.join(BASE, "data", "synthetic")
GT = os.path.join(BASE, "ground_truth")

def check(label, condition):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {label}")
    return condition

def main():
    master = list(csv.DictReader(open(os.path.join(SYN, "master_patients.csv"))))
    a_rows = list(csv.DictReader(open(os.path.join(SYN, "hospital_a.csv"))))
    b_data = json.load(open(os.path.join(SYN, "hospital_b.json")))
    gt = list(csv.DictReader(open(os.path.join(GT, "ground_truth.csv"))))

    a_ids = {r["Patient_ID"] for r in a_rows}
    b_ids = {p["MRN"] for p in b_data}

    all_pass = True
    all_pass &= check("500 master synthetic identities", len(master) == 500)
    all_pass &= check("400 Hospital A patients", len(a_ids) == 400)
    all_pass &= check("400 Hospital B patients", len(b_ids) == 400)

    matches = [r for r in gt if r["ground_truth"] == "MATCH"]
    reviews = [r for r in gt if r["ground_truth"] == "REVIEW"]
    shared_total = len(matches) + len(reviews)
    all_pass &= check("300 shared identities (MATCH+REVIEW in ground truth)", shared_total == 300)

    a_only = [r for r in gt if r["case_type"] == "A-only"]
    b_only = [r for r in gt if r["case_type"] == "B-only"]
    hard_neg = [r for r in gt if r["ground_truth"] == "NON_MATCH"]
    all_pass &= check("~100 A-only (accounting for hard negatives)", len(a_only) + len(hard_neg) <= 130)
    all_pass &= check("~100 B-only (accounting for hard negatives)", len(b_only) + len(hard_neg) <= 130)
    all_pass &= check("~30 hard negatives present", 25 <= len(hard_neg) <= 35)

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
    all_pass &= check("Case-type distribution matches target (Easy100/Moderate90/Difficult60/Ambiguous50)",
                       ct_counts == Counter({"Easy":100, "Moderate":90, "Difficult":60, "Ambiguous":50}))

    print()
    print("Ground truth label breakdown:", Counter(r["ground_truth"] for r in gt))
    print("Total ground truth rows:", len(gt))
    print()
    print("=== OVERALL:", "ALL CHECKS PASSED" if all_pass else "SOME CHECKS FAILED", "===")

if __name__ == "__main__":
    main()
