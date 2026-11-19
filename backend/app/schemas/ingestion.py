from uuid import UUID

from pydantic import BaseModel


class PatientSourceMapping(BaseModel):
    source_record_id: UUID
    concord_patient_id: UUID
    source_system: str
    source_patient_id: str


class IngestionResponse(BaseModel):
    source_system: str
    imported_count: int
    existing_count: int
    source_records: list[PatientSourceMapping]
