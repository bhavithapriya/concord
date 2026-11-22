from ai.agent.graph import graph
from ai.evaluation.metrics import calculate_metrics


def evaluate_patient_matching(test_cases):

    y_true = []
    y_pred = []

    for index, case in enumerate(test_cases, start=1):

        initial_state = {
            "patient_a": case["patient_a"],
            "patient_b": case["patient_b"],
            "comparison": {},
            "evidence": [],
            "llm_response": "",
            "match_result": "",
            "confidence": 0.0
        }

        result = graph.invoke(initial_state)

        expected = case["expected_decision"]
        predicted = result["match_result"]

        y_true.append(expected)
        y_pred.append(predicted)

        print(f"\n========== TEST CASE {index} ==========")
        print("Expected:", expected)
        print("Predicted:", predicted)
        print("Confidence:", result["confidence"])
        print("Reason:", result.get("llm_reason", "Not available"))
        print("Correct:", expected == predicted)

    print("\n========== EVALUATION METRICS ==========")

    metrics = calculate_metrics(y_true, y_pred)

    print("Accuracy:", metrics["accuracy"])
    print("Precision:", metrics["precision"])
    print("Recall:", metrics["recall"])
    print("F1 Score:", metrics["f1_score"])
    print("Confusion Matrix:", metrics["confusion_matrix"])
    print(metrics["classification_report"])

    return metrics


if __name__ == "__main__":
    test_cases = [
        # CASE 1: Strong matching evidence
        {
            "patient_a": {
                "first_name": "Anita",
                "last_name": "Rao",
                "date_of_birth": "1998-04-12",
                "gender": "Female",
                "phone": "9876543210"
            },
            "patient_b": {
                "first_name": "Anita",
                "last_name": "Rao",
                "date_of_birth": "1998-04-12",
                "gender": "Female",
                "phone": "9876543210"
            },
            "expected_decision": "MATCH"
        },

        # CASE 2: Conflicting phone number
        {
            "patient_a": {
                "first_name": "Kavya",
                "last_name": "Reddy",
                "date_of_birth": "1999-06-15",
                "gender": "Female",
                "phone": "9876543210"
            },
            "patient_b": {
                "first_name": "Kavya",
                "last_name": "Reddy",
                "date_of_birth": "1999-06-15",
                "gender": "Female",
                "phone": "9876543299"
            },
            "expected_decision": "REVIEW"
        },

        # CASE 3: Strongly different identities
        {
            "patient_a": {
                "first_name": "Anita",
                "last_name": "Rao",
                "date_of_birth": "1998-04-12",
                "gender": "Female",
                "phone": "9876543210"
            },
            "patient_b": {
                "first_name": "Rahul",
                "last_name": "Sharma",
                "date_of_birth": "1985-11-20",
                "gender": "Male",
                "phone": "9123456780"
            },
            "expected_decision": "NO_MATCH"
        },

        # CASE 4: Missing patient information
        {
            "patient_a": {
                "first_name": "Priya",
                "last_name": "Sharma",
                "date_of_birth": "1997-05-20",
                "gender": "Female",
                "phone": None
            },
            "patient_b": {
                "first_name": "Priya",
                "last_name": "Sharma",
                "date_of_birth": "1997-05-20",
                "gender": "Female",
                "phone": "9876543210"
            },
            "expected_decision": "REVIEW"
        },

        # CASE 5: Name spelling variation
        {
            "patient_a": {
                "first_name": "Anita",
                "last_name": "Rao",
                "date_of_birth": "1998-04-12",
                "gender": "Female",
                "phone": "9876543210"
            },
            "patient_b": {
                "first_name": "Anitha",
                "last_name": "Rao",
                "date_of_birth": "1998-04-12",
                "gender": "Female",
                "phone": "9876543210"
            },
            "expected_decision": "REVIEW"
        },

        # CASE 6: Conflicting date of birth
        {
            "patient_a": {
                "first_name": "Kavya",
                "last_name": "Reddy",
                "date_of_birth": "1999-06-15",
                "gender": "Female",
                "phone": "9876543210"
            },
            "patient_b": {
                "first_name": "Kavya",
                "last_name": "Reddy",
                "date_of_birth": "2000-06-15",
                "gender": "Female",
                "phone": "9876543210"
            },
            "expected_decision": "REVIEW"
        },

        # CASE 7: Partial identifier matches
        {
            "patient_a": {
                "first_name": "Meera",
                "last_name": "Krishna",
                "date_of_birth": "1996-08-10",
                "gender": None,
                "phone": None
            },
            "patient_b": {
                "first_name": "Meera",
                "last_name": "Krishna",
                "date_of_birth": None,
                "gender": None,
                "phone": None
            },
            "expected_decision": "REVIEW"
        }
    ]

    evaluate_patient_matching(test_cases)