"""
Shared terminology catalog for CONCORD synthetic dataset.
Each clinical concept carries codes from multiple systems so we can:
  1) write out terminology/*.csv reference tables
  2) drive realistic cross-hospital heterogeneity (same concept, different label)
"""

# Conditions: (icd10_code, snomed_code, canonical_name, [label variants used across records])
CONDITIONS = [
    ("E11.9", "44054006", "Type 2 Diabetes Mellitus",
     ["Type 2 Diabetes Mellitus", "Type II Diabetes", "T2DM", "type 2 diabetes"]),
    ("I10", "38341003", "Essential Hypertension",
     ["Essential Hypertension", "Hypertension", "HTN", "high blood pressure"]),
    ("J45.909", "195967001", "Asthma",
     ["Asthma", "Bronchial Asthma", "asthma unspecified"]),
    ("E78.5", "55822004", "Hyperlipidemia",
     ["Hyperlipidemia", "High Cholesterol", "dyslipidemia"]),
    ("K21.9", "235595009", "Gastroesophageal Reflux Disease",
     ["GERD", "Gastroesophageal Reflux Disease", "acid reflux"]),
    ("M54.5", "279039007", "Low Back Pain",
     ["Low Back Pain", "LBP", "back pain"]),
    ("F41.1", "21897009", "Generalized Anxiety Disorder",
     ["Generalized Anxiety Disorder", "GAD", "anxiety disorder"]),
    ("N39.0", "68566005", "Urinary Tract Infection",
     ["Urinary Tract Infection", "UTI", "urinary infection"]),
    ("J06.9", "54150009", "Upper Respiratory Infection",
     ["Upper Respiratory Infection", "URI", "common cold"]),
    ("E03.9", "40930008", "Hypothyroidism",
     ["Hypothyroidism", "Underactive Thyroid", "low thyroid"]),
    ("G43.909", "37796009", "Migraine",
     ["Migraine", "Migraine Headache", "chronic migraine"]),
    ("L20.9", "43116000", "Atopic Dermatitis",
     ["Atopic Dermatitis", "Eczema", "atopic eczema"]),
]

# Medications: (rxnorm_code, canonical_name, typical_dose, dose_unit, route, frequency)
MEDICATIONS = [
    ("860975", "Metformin", "500", "mg", "Oral", "BID"),
    ("197361", "Lisinopril", "10", "mg", "Oral", "OD"),
    ("896188", "Albuterol", "90", "mcg", "Inhalation", "PRN"),
    ("617310", "Atorvastatin", "20", "mg", "Oral", "OD"),
    ("40790", "Omeprazole", "20", "mg", "Oral", "OD"),
    ("161", "Acetaminophen", "500", "mg", "Oral", "TID"),
    ("312961", "Sertraline", "50", "mg", "Oral", "OD"),
    ("197517", "Nitrofurantoin", "100", "mg", "Oral", "BID"),
    ("966", "Amoxicillin", "500", "mg", "Oral", "TID"),
    ("966224", "Levothyroxine", "75", "mcg", "Oral", "OD"),
]

# Labs: (loinc_code, canonical_name, typical_value_range, unit_ucum, reference_range)
LABS = [
    ("4548-4", "Hemoglobin A1c", (5.5, 9.5), "%", "4.0-5.6"),
    ("2345-7", "Glucose, Fasting", (80, 220), "mg/dL", "70-99"),
    ("2093-3", "Total Cholesterol", (150, 260), "mg/dL", "<200"),
    ("2160-0", "Creatinine", (0.6, 1.6), "mg/dL", "0.6-1.2"),
    ("3016-3", "TSH", (0.3, 6.5), "mIU/L", "0.4-4.0"),
    ("718-7", "Hemoglobin", (10.5, 16.5), "g/dL", "12.0-16.0"),
    ("2951-2", "Sodium", (132, 148), "mmol/L", "135-145"),
    ("6690-2", "WBC Count", (3.5, 12.5), "10*3/uL", "4.5-11.0"),
]

# Procedures: (code, canonical_name)
PROCEDURES = [
    ("29303009", "Electrocardiogram"),
    ("71651007", "Chest X-ray"),
    ("252416005", "Echocardiography"),
    ("168731009", "Colonoscopy"),
]

# Allergies: (allergen, typical_reaction, typical_severity)
ALLERGIES = [
    ("Penicillin", "Rash", "Moderate"),
    ("Peanuts", "Anaphylaxis", "Severe"),
    ("Sulfa Drugs", "Hives", "Mild"),
    ("Latex", "Contact Dermatitis", "Mild"),
    ("Shellfish", "Swelling", "Moderate"),
]
