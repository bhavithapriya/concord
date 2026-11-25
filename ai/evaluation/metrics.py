"""
Evaluation metrics implementation without external dependencies (pure Python).
Computes TP, TN, FP, FN, precision, recall, F1, accuracy, confusion matrix,
and specific clinical matching rates: False Match Rate (FMR), False Non-Match Rate (FNMR),
and Human Review Routing Rate.
"""

def calculate_metrics(y_true, y_pred):
    labels = ["MATCH", "REVIEW", "NO_MATCH"]
    
    total = len(y_true)
    if total == 0:
        return {}

    correct = sum(1 for yt, yp in zip(y_true, y_pred) if yt == yp)
    accuracy = correct / total

    # Per-class TP, FP, FN, TN
    precision = {}
    recall = {}
    f1 = {}
    support = {}

    for label in labels:
        tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == label and yp == label)
        fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt != label and yp == label)
        fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == label and yp != label)
        sup = sum(1 for yt in y_true if yt == label)

        support[label] = sup
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_val = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0

        precision[label] = round(prec, 4)
        recall[label] = round(rec, 4)
        f1[label] = round(f1_val, 4)

    # 3x3 Confusion matrix: rows = true, cols = pred
    matrix = []
    for true_label in labels:
        row = []
        for pred_label in labels:
            count = sum(1 for yt, yp in zip(y_true, y_pred) if yt == true_label and yp == pred_label)
            row.append(count)
        matrix.append(row)

    # Clinical matching evaluation rates:
    # False Match Rate (FMR): Non-matches or ambiguous cases incorrectly predicted as MATCH
    true_non_matches_and_review = sum(1 for yt in y_true if yt in ("NO_MATCH", "REVIEW"))
    false_matches = sum(1 for yt, yp in zip(y_true, y_pred) if yt in ("NO_MATCH", "REVIEW") and yp == "MATCH")
    fmr = false_matches / true_non_matches_and_review if true_non_matches_and_review > 0 else 0.0

    # False Non-Match Rate (FNMR): True matches incorrectly predicted as NO_MATCH
    true_matches = sum(1 for yt in y_true if yt == "MATCH")
    false_non_matches = sum(1 for yt, yp in zip(y_true, y_pred) if yt == "MATCH" and yp == "NO_MATCH")
    fnmr = false_non_matches / true_matches if true_matches > 0 else 0.0

    # Human Review Routing Rate: Fraction of all cases routed to human review
    review_routed = sum(1 for yp in y_pred if yp == "REVIEW")
    review_rate = review_routed / total if total > 0 else 0.0

    # Build text classification report
    report_lines = [
        f"{'Label':<12} {'Precision':<10} {'Recall':<10} {'F1-Score':<10} {'Support':<8}",
        "-" * 50,
    ]
    for lbl in labels:
        report_lines.append(f"{lbl:<12} {precision[lbl]:<10.4f} {recall[lbl]:<10.4f} {f1[lbl]:<10.4f} {support[lbl]:<8}")

    return {
        "accuracy": round(accuracy, 4),
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "support": support,
        "confusion_matrix": matrix,
        "false_match_rate": round(fmr, 4),
        "false_non_match_rate": round(fnmr, 4),
        "review_routing_rate": round(review_rate, 4),
        "classification_report": "\n".join(report_lines)
    }
