from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class PatientBase(BaseModel):
    first_name: str
    last_name: str
    middle_name: str | None = None
    date_of_birth: date | str | None = None
    gender: str
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    postal_code: str | None = None
    marital_status: str | None = None


class PatientCreate(PatientBase):
    pass


class PatientResponse(PatientBase):
    concord_patient_id: UUID
    is_masked: bool = False

    model_config = ConfigDict(from_attributes=True)


class PatientUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    date_of_birth: date | str | None = None
    gender: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    postal_code: str | None = None
    marital_status: str | None = None


class RevealRequest(BaseModel):
    patient_id: UUID = Field(..., description="UUID of the patient to reveal")
    reason: str = Field(..., min_length=3, description="Justification for revealing patient PII")
    duration_minutes: int = Field(default=5, ge=1, le=15, description="Requested duration in minutes")


class RevealResponse(BaseModel):
    status: str
    revealed: bool
    patient_id: UUID
    reason: str
    duration_minutes: int
    expires_at: str


class RevealStatusResponse(BaseModel):
    revealed: bool
    patient_id: UUID | None = None
    remaining_seconds: int
    expires_at: str | None = None
    reason: str | None = None


class RevealHideRequest(BaseModel):
    patient_id: UUID | None = Field(default=None, description="Patient UUID to revoke reveal for")


class PatientSourceResponse(BaseModel):
    source_record_id: UUID
    concord_patient_id: UUID
    source_system: str
    source_patient_id: str

    model_config = ConfigDict(from_attributes=True)

