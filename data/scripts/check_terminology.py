
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from terminology_catalog import CONDITIONS

print("=== TERMINOLOGY QUALITY CHECK ===")

missing_codes = []

for icd10, snomed, name, variants in CONDITIONS:
    if not snomed or not snomed.strip():
        missing_codes.append((icd10, name))

print("Total condition concepts:", len(CONDITIONS))
print("Conditions missing SNOMED CT codes:", len(missing_codes))

for icd10, name in missing_codes:
    print(f"ICD-10: {icd10} | Condition: {name}")

if not missing_codes:
    print("All conditions have a SNOMED CT code entered.")
