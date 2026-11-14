import csv
from pathlib import Path

import pytest

from data.scripts import build_terminology


@pytest.mark.parametrize(
    ("writer_name", "relative_path", "header", "catalog_code", "catalog_row",
     "supplemental_row"),
    [
        (
            "write_icd10",
            "icd10/icd10_codes.csv",
            ["icd10_code", "canonical_name"],
            "E11.9",
            ["E11.9", "Type 2 Diabetes Mellitus"],
            ["X00.0", "Supplemental ICD-10 entry"],
        ),
        (
            "write_loinc",
            "loinc/loinc_codes.csv",
            ["loinc_code", "lab_name", "unit_ucum", "reference_range"],
            "4548-4",
            ["4548-4", "Hemoglobin A1c", "%", "4.0-5.6"],
            ["99999-9", "Supplemental lab", "mg/dL", "1-2"],
        ),
    ],
)
def test_builders_preserve_csv_only_rows(
    tmp_path,
    monkeypatch,
    writer_name,
    relative_path,
    header,
    catalog_code,
    catalog_row,
    supplemental_row,
):
    monkeypatch.setattr(build_terminology, "BASE", str(tmp_path))
    path = tmp_path / relative_path
    path.parent.mkdir(parents=True)

    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerow([catalog_code, "Outdated catalog duplicate", *(
            ["", ""] if len(header) == 4 else []
        )])
        writer.writerow(supplemental_row)
        writer.writerow(supplemental_row)
        writer.writerow(header)

    getattr(build_terminology, writer_name)()

    with path.open(newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    assert rows[0] == header
    data_rows = rows[1:]
    assert data_rows.count(supplemental_row) == 1
    assert data_rows.count(catalog_row) == 1
    assert all(row != header for row in data_rows)


def test_loinc_reference_table_has_no_placeholder_or_duplicate_codes():
    path = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "terminology"
        / "loinc"
        / "loinc_codes.csv"
    )

    with path.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    codes = [row["loinc_code"].strip() for row in rows]

    assert all(codes)
    assert all(code != "loinc_code" for code in codes)
    assert len(codes) == len(set(codes))
    assert all(row["lab_name"] != "PLACEHOLDER_DO_NOT_USE" for row in rows)
