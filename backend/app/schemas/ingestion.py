from uuid import UUID

from pydantic import BaseModel


class IngestionIssue(BaseModel):
    record_number: int
    source_patient_id: str | None = None
    field: str
    message: str


class IngestedSourceRecord(BaseModel):
    record_number: int
    concord_patient_id: UUID
    source_record_id: UUID
    source_patient_id: str


class IngestionResponse(BaseModel):
    dataset_name: str
    source_system: str
    total_records_received: int
    source_rows_received: int
    processed_records: int
    skipped_records: int
    rejected_records: int
    validation_warnings: list[IngestionIssue]
    errors: list[IngestionIssue]
    records: list[IngestedSourceRecord]
    clinical_records_saved: dict[str, int]
