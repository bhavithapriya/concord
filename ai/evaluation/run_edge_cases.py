from ai.agent.graph import graph
from ai.evaluation.edge_cases import FOURTEEN_EDGE_CASES
from ai.evaluation.metrics import calculate_metrics

def run():
    y_true = []
    y_pred = []
    results = []

    for case in FOURTEEN_EDGE_CASES:
        state = {
            "patient_a": case["patient_a"],
            "patient_b": case["patient_b"],
            "comparison": {},
            "evidence": [],
            "llm_response": "",
            "match_result": "",
            "confidence": 0.0,
        }
        res = graph.invoke(state)
        pred = res["match_result"]
        exp = case["expected_decision"]
        y_true.append(exp)
        y_pred.append(pred)
        results.append({
            "id": case["id"],
            "name": case["name"],
            "expected": exp,
            "predicted": pred,
            "confidence": res["confidence"],
            "match": pred == exp,
            "awaiting_human_review": res["awaiting_human_review"],
        })

    metrics = calculate_metrics(y_true, y_pred)
    print("=== 14 EDGE CASES RESULTS ===")
    for r in results:
        status = "PASS" if r["match"] else "FAIL"
        print(f"[{status}] {r['id']} ({r['name']}): Expected={r['expected']}, Pred={r['predicted']}, Conf={r['confidence']}")

    print("\n=== METRICS ===")
    print(f"Accuracy: {metrics['accuracy']:.4f}")
    print("Precision:", metrics["precision"])
    print("Recall:", metrics["recall"])
    print("F1-score:", metrics["f1_score"])
    print("Confusion Matrix (MATCH, REVIEW, NO_MATCH):", metrics["confusion_matrix"])

if __name__ == "__main__":
    run()
