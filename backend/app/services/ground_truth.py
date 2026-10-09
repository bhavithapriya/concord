from pathlib import Path
from typing import Any

import pandas as pd


DATA_DIR = Path(__file__).resolve().parents[3] / "data"


def load_ground_truth() -> pd.DataFrame:
    """
    Load Concord ground-truth evaluation data.
    """

    file_path = DATA_DIR / "ground_truth" / "ground_truth.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Ground truth file not found: {file_path}"
        )

    return pd.read_csv(file_path)


def validate_ground_truth(
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Validate the structure of the ground-truth dataset.
    """

    required_columns = {
        "hospital_a_patient_id",
        "hospital_b_patient_id",
        "ground_truth",
        "case_type",
    }

    missing_columns = required_columns - set(df.columns)

    if missing_columns:
        raise ValueError(
            f"Missing ground-truth columns: {missing_columns}"
        )

    valid_labels = {
        "MATCH",
        "NON_MATCH",
        "REVIEW",
        "UNMATCHED",
    }

    invalid_labels = set(df["ground_truth"].dropna().unique()) - valid_labels

    if invalid_labels:
        raise ValueError(
            f"Invalid ground-truth labels: {invalid_labels}"
        )

    return df