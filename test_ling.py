from ai.llm.ling import LingLLM
from ai.llm.inference import build_patient_matching_prompt


ling = LingLLM()


patient_a = {
    "Name": "Ananya Reddy",
    "Date of Birth": "2001-05-14",
    "Gender": "Female",
    "Phone": "9876543210",
    "Email": "ananya.reddy@gmail.com"
}

patient_b = {
    "Name": "Ananya Reddy",
    "Date of Birth": "2001-05-14",
    "Gender": "Female",
    "Phone": "9876543210",
    "Email": "ananya.r@gmail.com"
}


comparison = {
    "Name": {"patient_a": "Ananya Reddy", "patient_b": "Ananya Reddy", "match": True},
    "Date of Birth": {"patient_a": "2001-05-14", "patient_b": "2001-05-14", "match": True},
    "Gender": {"patient_a": "Female", "patient_b": "Female", "match": True},
    "Phone": {"patient_a": "9876543210", "patient_b": "9876543210", "match": True},
    "Email": {"patient_a": "ananya.reddy@gmail.com", "patient_b": "ananya.r@gmail.com", "match": False}
}

evidence = [
    "Name matches between the two patient records.",
    "Date of Birth matches between the two patient records.",
    "Gender matches between the two patient records.",
    "Phone matches between the two patient records.",
    "Email does not exactly match between the two patient records."
]


prompt = build_patient_matching_prompt(
    patient_a=patient_a,
    patient_b=patient_b,
    comparison=comparison,
    evidence=evidence
)


response = ling.generate(prompt)


print("\n--- LING PATIENT MATCHING RESULT ---")
print(response)