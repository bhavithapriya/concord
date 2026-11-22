from sklearn.metrics import (
    accuracy_score,
    precision_recall_fscore_support,
    confusion_matrix,
    classification_report,
)


def calculate_metrics(y_true, y_pred):

    labels = ["MATCH", "REVIEW", "NO_MATCH"]

    accuracy = accuracy_score(y_true, y_pred)

    precision, recall, f1, support = precision_recall_fscore_support(
        y_true,
        y_pred,
        labels=labels,
        zero_division=0
    )

    matrix = confusion_matrix(
        y_true,
        y_pred,
        labels=labels
    )

    report = classification_report(
        y_true,
        y_pred,
        labels=labels,
        zero_division=0
    )

    return {
        "accuracy": accuracy,
        "precision": dict(zip(labels, precision)),
        "recall": dict(zip(labels, recall)),
        "f1_score": dict(zip(labels, f1)),
        "confusion_matrix": matrix.tolist(),
        "classification_report": report
    }
