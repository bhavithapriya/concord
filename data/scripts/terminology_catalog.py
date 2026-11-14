"""
Shared terminology catalog for CONCORD synthetic dataset.
Each clinical concept carries codes from multiple systems so we can:
  1) write out terminology/*.csv reference tables
  2) drive realistic cross-hospital heterogeneity (same concept, different label)
"""

# Conditions: (icd10_code, snomed_code, canonical_name, [label variants used across records])


CONDITIONS = [
    # 1. Endocrine and metabolic conditions
    ("E11.9", "44054006", "Type 2 Diabetes Mellitus",
     ["Type 2 Diabetes Mellitus", "Type II Diabetes", "T2DM",
      "type 2 diabetes", "Type 2 DM", "Diabetes Mellitus Type 2"]),

    ("E10.9", "46635009", "Type 1 Diabetes Mellitus",
     ["Type 1 Diabetes Mellitus", "Type I Diabetes", "T1DM",
      "Type 1 DM"]),

    ("E03.9", "40930008", "Hypothyroidism",
     ["Hypothyroidism", "Underactive Thyroid", "low thyroid"]),

    ("E05.90", "34486009", "Thyrotoxicosis, Unspecified",
     ["Thyrotoxicosis", "Hyperthyroidism", "Overactive Thyroid"]),

    ("E78.5", "55822004", "Hyperlipidemia",
     ["Hyperlipidemia", "High Cholesterol", "Dyslipidemia",
      "Dyslipidaemia"]),

    ("E66.9", "414910001", "Obesity, Unspecified",
     ["Obesity", "Obese", "Excess Body Weight"]),

    ("E55.9", "34713006", "Vitamin D Deficiency, Unspecified",
     ["Vitamin D Deficiency", "Low Vitamin D"]),

    # 2. Cardiovascular conditions
    ("I10", "38341003", "Essential Hypertension",
     ["Essential Hypertension", "Hypertension", "HTN",
      "High Blood Pressure", "High BP"]),

    ("I25.10", "53741008", "Atherosclerotic Heart Disease",
     ["Atherosclerotic Heart Disease", "Coronary Artery Disease",
      "CAD", "Coronary Heart Disease"]),

    ("I50.9", "429007001", "Heart Failure, Unspecified",
     ["Heart Failure", "Congestive Heart Failure", "CHF"]),

    ("I48.91", "42717000", "Atrial Fibrillation, Unspecified",
     ["Atrial Fibrillation", "AF", "AFib"]),

    ("I63.9", "230690007", "Cerebral Infarction, Unspecified",
     ["Cerebral Infarction", "Ischemic Stroke", "Stroke"]),

    ("I83.90", "128060009", "Varicose Veins of Unspecified Lower Extremity",
     ["Varicose Veins", "Leg Varicose Veins"]),

    # 3. Respiratory conditions
    ("J45.909", "195967001", "Asthma",
     ["Asthma", "Bronchial Asthma", "Asthma Unspecified"]),

    ("J44.9", "13645005", "Chronic Obstructive Pulmonary Disease",
     ["Chronic Obstructive Pulmonary Disease", "COPD",
      "Chronic Obstructive Lung Disease"]),

    ("J06.9", "54150009", "Acute Upper Respiratory Infection, Unspecified",
     ["Upper Respiratory Infection", "URI", "Common Cold",
      "Acute URI"]),

    ("J18.9", "233604007", "Pneumonia, Unspecified Organism",
     ["Pneumonia", "Lung Infection", "Community-Acquired Pneumonia"]),

    ("J20.9", "10509002", "Acute Bronchitis, Unspecified",
     ["Acute Bronchitis", "Bronchitis"]),

    ("J30.9", "61582004", "Allergic Rhinitis, Unspecified",
     ["Allergic Rhinitis", "Nasal Allergy", "Hay Fever"]),

    # 4. Kidney and urinary conditions
    ("N39.0", "68566005", "Urinary Tract Infection",
     ["Urinary Tract Infection", "UTI", "Urinary Infection"]),

    ("N18.9", "709044004", "Chronic Kidney Disease, Unspecified",
     ["Chronic Kidney Disease", "CKD", "Chronic Renal Disease"]),

    ("N17.9", "14669001", "Acute Kidney Failure, Unspecified",
     ["Acute Kidney Injury", "AKI", "Acute Renal Failure"]),

    ("N20.0", "95570007", "Calculus of Kidney",
     ["Kidney Stone", "Renal Calculus", "Nephrolithiasis"]),

    # 5. Digestive conditions
    ("K21.9", "235595009", "Gastroesophageal Reflux Disease",
     ["GERD", "Gastroesophageal Reflux Disease", "Acid Reflux",
      "Gastro-oesophageal Reflux Disease"]),

    ("K29.70", "155660002", "Gastritis, Unspecified, Without Bleeding",
     ["Gastritis", "Inflammation of Stomach"]),

    ("K59.00", "14760008", "Constipation, Unspecified",
     ["Constipation", "Chronic Constipation"]),

    ("K58.9", "427218005", "Irritable Bowel Syndrome Without Diarrhea",
     ["Irritable Bowel Syndrome", "IBS"]),

    ("K76.0", "197321003", "Fatty Liver, Not Elsewhere Classified",
     ["Fatty Liver", "Hepatic Steatosis"]),

    # 6. Neurological conditions
    ("G43.909", "37796009", "Migraine, Unspecified, Not Intractable",
     ["Migraine", "Migraine Headache", "Migraine Disorder"]),

    ("G44.209", "398057008", "Tension-Type Headache, Unspecified",
     ["Tension Headache", "Tension-Type Headache"]),

    ("G40.909", "84757009", "Epilepsy, Unspecified, Not Intractable",
     ["Epilepsy", "Seizure Disorder"]),

    ("G62.9", "302226006", "Polyneuropathy, Unspecified",
     ["Peripheral Neuropathy", "Neuropathy"]),

    # 7. Mental and behavioural conditions
    ("F41.1", "21897009", "Generalized Anxiety Disorder",
     ["Generalized Anxiety Disorder", "GAD", "Anxiety Disorder"]),

    ("F32.A", "35489007", "Depression, Unspecified",
     ["Depression", "Depressive Disorder", "Low Mood"]),

    ("F51.01", "24160002", "Primary Insomnia",
     ["Insomnia", "Difficulty Sleeping", "Sleep Disorder"]),

    # 8. Musculoskeletal conditions
    ("M54.50", "279039007", "Low Back Pain, Unspecified",
     ["Low Back Pain", "LBP", "Back Pain"]),

    ("M17.9", "239853006", "Osteoarthritis of Knee, Unspecified",
     ["Knee Osteoarthritis", "Knee OA", "Osteoarthritis of Knee"]),

    ("M25.50", "57676002", "Joint Pain, Unspecified",
     ["Joint Pain", "Arthralgia"]),

    ("M79.3", "420543003", "Panniculitis, Unspecified",
     ["Panniculitis"]),

    # 9. Skin conditions
    ("L20.9", "43116000", "Atopic Dermatitis",
     ["Atopic Dermatitis", "Eczema", "Atopic Eczema"]),

    ("L30.9", "40977000", "Dermatitis, Unspecified",
     ["Dermatitis", "Skin Inflammation"]),

    ("L50.9", "49436004", "Urticaria, Unspecified",
     ["Urticaria", "Hives"]),

    # 10. Infectious and other common conditions
    ("B35.4", "5262007", "Tinea Corporis",
     ["Tinea Corporis", "Ringworm of Body", "Ringworm"]),

    ("B18.1", "10295004", "Chronic Viral Hepatitis B Without Delta-Agent",
     ["Chronic Hepatitis B", "Hepatitis B"]),

    ("D50.9", "62247000", "Iron Deficiency Anemia, Unspecified",
     ["Iron Deficiency Anemia", "Iron Deficiency Anaemia",
      "IDA"]),

    ("D64.9", "271737000", "Anemia, Unspecified",
     ["Anemia", "Anaemia"]),

    # 11. Women's health
    ("N92.6", "80182007", "Irregular Menstruation, Unspecified",
     ["Irregular Menstruation", "Irregular Periods"]),

    ("N91.2", "30722002", "Amenorrhea, Unspecified",
     ["Amenorrhea", "Absent Menstrual Periods"]),

    # 12. Eye conditions
    ("H10.9", "9826008", "Conjunctivitis, Unspecified",
     ["Conjunctivitis", "Pink Eye"]),

    ("H52.4", "60541005", "Presbyopia",
     ["Presbyopia", "Age-Related Difficulty Focusing"]),

    # 13. Other common conditions
    ("R51.9", "27173000", "Headache, Unspecified",
     ["Headache", "Head Pain"]),

    ("R50.9", "386661006", "Fever, Unspecified",
     ["Fever", "Elevated Temperature"]),

    ("R05.9", "49727002", "Cough, Unspecified",
     ["Cough", "Persistent Cough"]),

    ("R10.9", "21522001", "Unspecified Abdominal Pain",
     ["Abdominal Pain", "Stomach Pain", "Belly Pain"]),

    ("R42", "25064002", "Dizziness and Giddiness",
     ["Dizziness", "Giddiness", "Feeling Dizzy"]),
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
    ("2345-7", "Glucose, Serum/Plasma", (80, 220), "mg/dL", "70-99"),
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
    ("Ibuprofen", "Stomach Upset", "Mild"),
    ("Morphine", "Itching", "Mild"),
    ("Cephalosporins", "Rash", "Moderate"),
    ("Erythromycin", "Nausea", "Mild"),
    ("Tetracycline", "Photosensitivity", "Mild"),
    ("Ciprofloxacin", "Tendon Pain", "Moderate"),
    ("Vancomycin", "Flushing", "Moderate"),
    ("Naproxen", "Hives", "Moderate"),
    ("Contrast Dye", "Hives", "Moderate"),
    ("Iodine", "Contact Dermatitis", "Mild"),
    ("Lidocaine", "Rash", "Mild"),
    ("Insulin", "Injection Site Reaction", "Mild"),
    ("Milk", "Digestive Upset", "Mild"),
    ("Soy", "Hives", "Mild"),
    ("Wheat", "Digestive Upset", "Mild"),
    ("Fish", "Hives", "Moderate"),
    ("Sesame", "Swelling", "Moderate"),
    ("Mustard", "Rash", "Mild"),
    ("Corn", "Digestive Upset", "Mild"),
    ("Strawberries", "Hives", "Mild"),
    ("Wasp Stings", "Anaphylaxis", "Severe"),
    ("Fire Ant Stings", "Swelling", "Moderate"),
    ("Dust Mites", "Sneezing", "Mild"),
    ("Pollen", "Runny Nose", "Mild"),
    ("Pet Dander", "Sneezing", "Mild"),
    ("Mold", "Wheezing", "Moderate"),
    ("Cockroach", "Wheezing", "Moderate"),
    ("Nickel", "Contact Dermatitis", "Mild"),
    ("Adhesive Tape", "Skin Irritation", "Mild"),
    ("Fragrance", "Contact Dermatitis", "Mild"),
    ("Chlorhexidine", "Rash", "Moderate"),
    ("Neomycin", "Contact Dermatitis", "Mild"),
]


# Administrative terminology for CONCORD referral coordination.
# These are workflow terms, NOT clinical diagnosis codes.

REFERRAL_TERMS = [
    {
        "concept_id": "REF001",
        "canonical_name": "Referral Initiation",
        "label_variants": [
            "New Referral",
            "Referral Created",
            "Initiate Referral",
        ],
    },
    {
        "concept_id": "REF002",
        "canonical_name": "Referral Acceptance",
        "label_variants": [
            "Referral Accepted",
            "Accepted by Receiving Facility",
        ],
    },
    {
        "concept_id": "REF003",
        "canonical_name": "Referral Decline",
        "label_variants": [
            "Referral Rejected",
            "Referral Not Accepted",
            "Declined by Receiving Facility",
        ],
    },
    {
        "concept_id": "REF004",
        "canonical_name": "Transfer Initiation",
        "label_variants": [
            "Patient Transfer Started",
            "Transfer Initiated",
        ],
    },
    {
        "concept_id": "REF005",
        "canonical_name": "Arrival Confirmation",
        "label_variants": [
            "Patient Arrived",
            "Arrival Confirmed",
            "Receiving Facility Arrival",
        ],
    },
    {
        "concept_id": "REF006",
        "canonical_name": "Referral Closure",
        "label_variants": [
            "Referral Completed",
            "Close Referral",
            "Referral Closed",
        ],
    },
    {
        "concept_id": "REF007",
        "canonical_name": "Referral Pending Acceptance",
        "label_variants": [
            "Awaiting Hospital Response",
            "Pending Hospital Acceptance",
        ],
    },
    {
        "concept_id": "REF008",
        "canonical_name": "Facility Capacity Update",
        "label_variants": [
            "Bed Availability Update",
            "Capacity Status Update",
        ],
    },
]
