"""
Standard 14 edge case evaluation dataset for Concord AI patient matching verification.

Covers:
1. Exact match across all fields.
2. Identical demographics, minor name spelling variations (typos).
3. Identical demographics, nickname vs legal name.
4. Identical demographics, transposed first and last name.
5. Identical demographics, date of birth format discrepancies.
6. Identical demographics, phone number format discrepancies.
7. Identical demographics, missing phone number.
8. Identical demographics, missing date of birth.
9. Identical demographics, address change / different address.
10. Same name, same date of birth, different gender.
11. Same name, different date of birth (parent/child or unrelated).
12. Same address, same phone, completely different name and DOB (family members).
13. Completely distinct identities across all fields.
14. Missing or corrupted fields across multiple demographic attributes.
"""

FOURTEEN_EDGE_CASES = [
    # 1. Exact match across all fields
    {
        "id": "EDGE-01",
        "name": "Exact match across all fields",
        "patient_a": {
            "first_name": "Anita",
            "last_name": "Rao",
            "date_of_birth": "1998-04-12",
            "gender": "Female",
            "phone": "9876543210",
            "email": "anita.rao@example.com",
            "address": "123 Indiranagar, Bangalore",
            "postal_code": "560038",
        },
        "patient_b": {
            "first_name": "Anita",
            "last_name": "Rao",
            "date_of_birth": "1998-04-12",
            "gender": "Female",
            "phone": "9876543210",
            "email": "anita.rao@example.com",
            "address": "123 Indiranagar, Bangalore",
            "postal_code": "560038",
        },
        "expected_decision": "MATCH",
        "description": "All demographic identifiers are identical."
    },

    # 2. Identical demographics, minor name spelling variations (typos)
    {
        "id": "EDGE-02",
        "name": "Minor name spelling variation (typo)",
        "patient_a": {
            "first_name": "Anita",
            "last_name": "Rao",
            "date_of_birth": "1998-04-12",
            "gender": "Female",
            "phone": "9876543210",
            "address": "123 Indiranagar, Bangalore",
        },
        "patient_b": {
            "first_name": "Anitha",
            "last_name": "Rao",
            "date_of_birth": "1998-04-12",
            "gender": "Female",
            "phone": "9876543210",
            "address": "123 Indiranagar, Bangalore",
        },
        "expected_decision": "REVIEW",
        "description": "Slight spelling discrepancy in first name requiring human verification."
    },

    # 3. Identical demographics, nickname vs legal name
    {
        "id": "EDGE-03",
        "name": "Nickname vs legal name",
        "patient_a": {
            "first_name": "Robert",
            "last_name": "Smith",
            "date_of_birth": "1980-07-22",
            "gender": "Male",
            "phone": "9845012345",
            "address": "45 Park Street, Kolkata",
        },
        "patient_b": {
            "first_name": "Bob",
            "last_name": "Smith",
            "date_of_birth": "1980-07-22",
            "gender": "Male",
            "phone": "9845012345",
            "address": "45 Park Street, Kolkata",
        },
        "expected_decision": "REVIEW",
        "description": "Robert vs Bob requires human confirmation."
    },

    # 4. Identical demographics, transposed first and last name
    {
        "id": "EDGE-04",
        "name": "Transposed first and last name",
        "patient_a": {
            "first_name": "Kumar",
            "last_name": "Suresh",
            "date_of_birth": "1988-11-03",
            "gender": "Male",
            "phone": "9811223344",
        },
        "patient_b": {
            "first_name": "Suresh",
            "last_name": "Kumar",
            "date_of_birth": "1988-11-03",
            "gender": "Male",
            "phone": "9811223344",
        },
        "expected_decision": "REVIEW",
        "description": "First and last name transposed; must not auto-match or false-reject."
    },

    # 5. Identical demographics, date of birth format discrepancies
    {
        "id": "EDGE-05",
        "name": "Date of birth format discrepancy",
        "patient_a": {
            "first_name": "Sunita",
            "last_name": "Verma",
            "date_of_birth": "1992-05-18",
            "gender": "Female",
            "phone": "9822334455",
            "email": "sunita.v@example.org",
        },
        "patient_b": {
            "first_name": "Sunita",
            "last_name": "Verma",
            "date_of_birth": "18/05/1992",  # Different format
            "gender": "Female",
            "phone": "9822334455",
            "email": "sunita.v@example.org",
        },
        "expected_decision": "REVIEW",
        "description": "Non-standard date of birth format requires verification."
    },

    # 6. Identical demographics, phone number format discrepancies
    {
        "id": "EDGE-06",
        "name": "Phone number formatting discrepancy",
        "patient_a": {
            "first_name": "Deepak",
            "last_name": "Chopra",
            "date_of_birth": "1975-03-30",
            "gender": "Male",
            "phone": "987-654-3210",
            "email": "deepak.c@example.com",
        },
        "patient_b": {
            "first_name": "Deepak",
            "last_name": "Chopra",
            "date_of_birth": "1975-03-30",
            "gender": "Male",
            "phone": "(987) 654 3210",
            "email": "deepak.c@example.com",
        },
        "expected_decision": "MATCH",
        "description": "Phone normalization strips dashes, parentheses, spaces to match identical 10 digits."
    },

    # 7. Identical demographics, missing phone number
    {
        "id": "EDGE-07",
        "name": "Missing phone number",
        "patient_a": {
            "first_name": "Priya",
            "last_name": "Sharma",
            "date_of_birth": "1997-05-20",
            "gender": "Female",
            "phone": None,
            "address": "404 Lake View Road, Chennai",
        },
        "patient_b": {
            "first_name": "Priya",
            "last_name": "Sharma",
            "date_of_birth": "1997-05-20",
            "gender": "Female",
            "phone": "9876543210",
            "address": "404 Lake View Road, Chennai",
        },
        "expected_decision": "REVIEW",
        "description": "Missing secondary identifier phone routes to human review."
    },

    # 8. Identical demographics, missing date of birth
    {
        "id": "EDGE-08",
        "name": "Missing date of birth",
        "patient_a": {
            "first_name": "Vikram",
            "last_name": "Singh",
            "date_of_birth": None,
            "gender": "Male",
            "phone": "9819283746",
            "address": "Flat 302, Green Meadows, Pune",
        },
        "patient_b": {
            "first_name": "Vikram",
            "last_name": "Singh",
            "date_of_birth": "1984-09-14",
            "gender": "Male",
            "phone": "9819283746",
            "address": "Flat 302, Green Meadows, Pune",
        },
        "expected_decision": "REVIEW",
        "description": "Missing primary demographic DOB cannot be auto-confirmed."
    },

    # 9. Identical demographics, address change / different address
    {
        "id": "EDGE-09",
        "name": "Different address (relocation)",
        "patient_a": {
            "first_name": "Rajesh",
            "last_name": "Patel",
            "date_of_birth": "1983-12-05",
            "gender": "Male",
            "phone": "9988776655",
            "email": "rajesh.patel@example.com",
            "address": "12 Navrangpura, Ahmedabad",
        },
        "patient_b": {
            "first_name": "Rajesh",
            "last_name": "Patel",
            "date_of_birth": "1983-12-05",
            "gender": "Male",
            "phone": "9988776655",
            "email": "rajesh.patel@example.com",
            "address": "88 BKC Road, Mumbai",
        },
        "expected_decision": "REVIEW",
        "description": "Conflict in address triggers safety boundary REVIEW."
    },

    # 10. Same name, same date of birth, different gender
    {
        "id": "EDGE-10",
        "name": "Same name and DOB, conflicting gender",
        "patient_a": {
            "first_name": "Kiran",
            "last_name": "Nair",
            "date_of_birth": "1995-02-14",
            "gender": "Female",
            "phone": "9812345678",
        },
        "patient_b": {
            "first_name": "Kiran",
            "last_name": "Nair",
            "date_of_birth": "1995-02-14",
            "gender": "Male",
            "phone": "9812345678",
        },
        "expected_decision": "REVIEW",
        "description": "Conflicting gender indicator must be verified by a human."
    },

    # 11. Same name, different date of birth (parent/child or unrelated)
    {
        "id": "EDGE-11",
        "name": "Same name, different date of birth (parent/child)",
        "patient_a": {
            "first_name": "Arun",
            "last_name": "Gupta",
            "date_of_birth": "1960-01-15",
            "gender": "Male",
            "phone": "9876501234",
            "address": "B-14 Civil Lines, Jaipur",
        },
        "patient_b": {
            "first_name": "Arun",
            "last_name": "Gupta",
            "date_of_birth": "1990-08-20",
            "gender": "Male",
            "phone": "9876501234",
            "address": "B-14 Civil Lines, Jaipur",
        },
        "expected_decision": "REVIEW",
        "description": "Different birth dates with shared family phone/name routes to REVIEW."
    },

    # 12. Same address, same phone, completely different name and DOB (family members)
    {
        "id": "EDGE-12",
        "name": "Same address and phone, different name and DOB (family members)",
        "patient_a": {
            "first_name": "Ramesh",
            "last_name": "Deshmukh",
            "date_of_birth": "1958-06-10",
            "gender": "Male",
            "phone": "9820011223",
            "address": "702 Shivaji Nagar, Pune",
        },
        "patient_b": {
            "first_name": "Sneha",
            "last_name": "Kulkarni",
            "date_of_birth": "1992-10-25",
            "gender": "Female",
            "phone": "9820011223",
            "address": "702 Shivaji Nagar, Pune",
        },
        "expected_decision": "NO_MATCH",
        "description": "Distinct first and last name and DOB represent different individuals despite shared contact info."
    },

    # 13. Completely distinct identities across all fields
    {
        "id": "EDGE-13",
        "name": "Completely distinct identities across all fields",
        "patient_a": {
            "first_name": "Anita",
            "last_name": "Rao",
            "date_of_birth": "1998-04-12",
            "gender": "Female",
            "phone": "9876543210",
            "email": "anita.rao@example.com",
            "address": "123 Indiranagar, Bangalore",
        },
        "patient_b": {
            "first_name": "Rahul",
            "last_name": "Sharma",
            "date_of_birth": "1985-11-20",
            "gender": "Male",
            "phone": "9123456780",
            "email": "rahul.sharma@example.com",
            "address": "55 Connaught Place, New Delhi",
        },
        "expected_decision": "NO_MATCH",
        "description": "Every single demographic field is distinct."
    },

    # 14. Missing or corrupted fields across multiple demographic attributes
    {
        "id": "EDGE-14",
        "name": "Missing/corrupted fields across multiple attributes",
        "patient_a": {
            "first_name": "Meera",
            "last_name": "Krishna",
            "date_of_birth": None,
            "gender": None,
            "phone": None,
            "address": None,
        },
        "patient_b": {
            "first_name": "Meera",
            "last_name": "Krishna",
            "date_of_birth": None,
            "gender": None,
            "phone": None,
            "address": None,
        },
        "expected_decision": "REVIEW",
        "description": "Only name available; missing all secondary fields routes safely to REVIEW."
    },
]
