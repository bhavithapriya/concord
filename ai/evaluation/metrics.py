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


import json
import statistics
from pathlib import Path

VALID_GROUND_TRUTH = {"TRUE_MATCH", "TRUE_NON_MATCH", "AMBIGUOUS"}
VALID_PREDICTIONS = {"MATCH", "NO_MATCH", "REVIEW"}


def _safe_div(num: float, den: float) -> float | None:
    return round(num / den, 4) if den > 0 else None


def _confidence_stats(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "min": None, "max": None, "mean": None, "median": None}
    return {
        "count": len(values),
        "min": round(min(values), 4),
        "max": round(max(values), 4),
        "mean": round(statistics.mean(values), 4),
        "median": round(statistics.median(values), 4),
    }


def calculate_clinical_evaluation_metrics(records: list[dict]) -> dict:
    """
    Evaluate patient matching predictions against ground-truth labels:
    TRUE_MATCH, TRUE_NON_MATCH, AMBIGUOUS.

    REVIEW is treated as a legitimate third decision and is never silently
    counted as MATCH or NO_MATCH in binary confusion metrics.
    """
    if not records:
        return {
            "total_cases": 0,
            "error": "Empty evaluation dataset",
        }

    for idx, rec in enumerate(records):
        gt = rec.get("ground_truth")
        pred = rec.get("prediction")
        if gt not in VALID_GROUND_TRUTH:
            raise ValueError(f"Record {idx} has invalid or missing ground_truth: {gt!r}")
        if pred not in VALID_PREDICTIONS:
            raise ValueError(f"Record {idx} has invalid or missing prediction: {pred!r}")
        conf = rec.get("confidence")
        if conf is not None:
            conf_val = float(conf)
            if conf_val < 0.0 or conf_val > 1.0:
                raise ValueError(
                    f"Record {idx} has confidence outside [0.0, 1.0]: {conf_val}"
                )

    total = len(records)
    gt_counts = {k: sum(1 for r in records if r["ground_truth"] == k) for k in VALID_GROUND_TRUTH}
    pred_counts = {k: sum(1 for r in records if r["prediction"] == k) for k in VALID_PREDICTIONS}

    # Binary confusion matrix on established binary ground truth (excluding REVIEW predictions)
    tp = sum(1 for r in records if r["ground_truth"] == "TRUE_MATCH" and r["prediction"] == "MATCH")
    tn = sum(1 for r in records if r["ground_truth"] == "TRUE_NON_MATCH" and r["prediction"] == "NO_MATCH")
    fp = sum(1 for r in records if r["ground_truth"] == "TRUE_NON_MATCH" and r["prediction"] == "MATCH")
    fn = sum(1 for r in records if r["ground_truth"] == "TRUE_MATCH" and r["prediction"] == "NO_MATCH")

    precision = _safe_div(tp, tp + fp)
    recall = _safe_div(tp, tp + fn)
    specificity = _safe_div(tn, tn + fp)
    f1_score = (
        round((2 * precision * recall) / (precision + recall), 4)
        if (precision is not None and recall is not None and (precision + recall) > 0)
        else None
    )
    binary_decided = tp + tn + fp + fn
    binary_accuracy = _safe_div(tp + tn, binary_decided)
    automatic_decision_coverage = _safe_div(binary_decided, total)
    selective_error_rate = _safe_div(fp + fn, binary_decided)

    # Safety metrics: FMR = FP / actual TRUE_NON_MATCH; FNMR = FN / actual TRUE_MATCH
    fmr = _safe_div(fp, gt_counts["TRUE_NON_MATCH"])
    fnmr = _safe_div(fn, gt_counts["TRUE_MATCH"])

    # REVIEW analysis
    review_total = pred_counts["REVIEW"]
    review_ambiguous = sum(
        1 for r in records if r["ground_truth"] == "AMBIGUOUS" and r["prediction"] == "REVIEW"
    )
    review_true_match = sum(
        1 for r in records if r["ground_truth"] == "TRUE_MATCH" and r["prediction"] == "REVIEW"
    )
    review_true_non_match = sum(
        1 for r in records if r["ground_truth"] == "TRUE_NON_MATCH" and r["prediction"] == "REVIEW"
    )

    # Confidence analysis
    all_confs = [float(r["confidence"]) for r in records if r.get("confidence") is not None]
    by_decision_confs = {
        d: [
            float(r["confidence"])
            for r in records
            if r["prediction"] == d and r.get("confidence") is not None
        ]
        for d in VALID_PREDICTIONS
    }
    high_conf_incorrect = [
        r.get("case_id")
        for r in records
        if r.get("confidence") is not None
        and float(r["confidence"]) >= 0.8
        and (
            (r["ground_truth"] == "TRUE_NON_MATCH" and r["prediction"] == "MATCH")
            or (r["ground_truth"] == "TRUE_MATCH" and r["prediction"] == "NO_MATCH")
        )
    ]

    return {
        "total_cases": total,
        "automatic_decided_cases": binary_decided,
        "automatic_decision_coverage": automatic_decision_coverage,
        "selective_error_rate": selective_error_rate,
        "ground_truth_counts": gt_counts,
        "prediction_counts": pred_counts,
        "confusion_matrix": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
        "classification_metrics": {
            "precision": precision,
            "recall": recall,
            "specificity": specificity,
            "f1_score": f1_score,
            "binary_accuracy": binary_accuracy,
        },
        "safety_metrics": {
            "false_match_rate": fmr,
            "false_non_match_rate": fnmr,
        },
        "review_analysis": {
            "total_review": review_total,
            "review_routing_rate": _safe_div(review_total, total),
            "review_rate_ambiguous": _safe_div(review_ambiguous, gt_counts["AMBIGUOUS"]),
            "review_rate_true_match": _safe_div(review_true_match, gt_counts["TRUE_MATCH"]),
            "review_rate_true_non_match": _safe_div(
                review_true_non_match, gt_counts["TRUE_NON_MATCH"]
            ),
            "correct_auto_match": tp,
            "correct_auto_no_match": tn,
            "appropriate_review": review_ambiguous,
            "unnecessary_review": review_true_match + review_true_non_match,
            "unsafe_auto_match": fp,
            "unsafe_auto_no_match": fn,
        },
        "confidence_analysis": {
            "overall": _confidence_stats(all_confs),
            "by_decision": {d: _confidence_stats(v) for d, v in by_decision_confs.items()},
            "high_confidence_incorrect_cases": high_conf_incorrect,
        },
    }


def generate_evaluation_reports(
    summary: dict,
    json_path: Path,
    md_path: Path,
    *,
    mode_label: str = "OFFLINE_MOCKED",
) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps({"mode": mode_label, **summary}, indent=2), encoding="utf-8")

    cm = summary.get("confusion_matrix", {})
    cls = summary.get("classification_metrics", {})
    saf = summary.get("safety_metrics", {})
    rev = summary.get("review_analysis", {})
    md = "\n".join(
        [
            f"# Concord AI Evaluation Report ({mode_label})",
            "",
            f"- Total cases: {summary.get('total_cases', 0)}",
            f"- Confusion matrix (binary): TP={cm.get('tp')}, TN={cm.get('tn')}, FP={cm.get('fp')}, FN={cm.get('fn')}",
            f"- Precision: {cls.get('precision')}, Recall: {cls.get('recall')}, Specificity: {cls.get('specificity')}, F1: {cls.get('f1_score')}",
            f"- FMR: {saf.get('false_match_rate')}, FNMR: {saf.get('false_non_match_rate')}",
            f"- REVIEW routing rate: {rev.get('review_routing_rate')} ({rev.get('total_review')} cases)",
        ]
    )
    md_path.write_text(md, encoding="utf-8")
