from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PatientBase(BaseModel):
    first_name: str
    last_name: str
    middle_name: str | None = None
    date_of_birth: date | None = None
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

    model_config = ConfigDict(from_attributes=True)

class PatientUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    middle_name: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    postal_code: str | None = None
    marital_status: str | None = None