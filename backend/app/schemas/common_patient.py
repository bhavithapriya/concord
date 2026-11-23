from datetime import date
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class Encounter(BaseModel):
    encounter_id: Optional[str] = None
    type: Optional[str] = Field(default=None, max_length=100)
    encounter_date: Optional[date] = None
    reason: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=50)


class Condition(BaseModel):
    condition_id: Optional[str] = None
    diagnosis: Optional[str] = Field(default=None, max_length=255)
    code: Optional[str] = Field(default=None, max_length=100)
    description: Optional[str] = None
    status: Optional[str] = Field(default=None, max_length=50)
    onset_date: Optional[date] = None


class Medication(BaseModel):
    medication_id: Optional[str] = None
    medication: Optional[str] = Field(default=None, max_length=255)
    code: Optional[str] = Field(default=None, max_length=100)
    dose: Optional[str] = Field(default=None, max_length=100)
    unit: Optional[str] = Field(default=None, max_length=50)
    route: Optional[str] = Field(default=None, max_length=100)
    frequency: Optional[str] = Field(default=None, max_length=100)
    status: Optional[str] = Field(default=None, max_length=50)


class Observation(BaseModel):
    observation_id: Optional[str] = None
    test: Optional[str] = Field(default=None, max_length=255)
    code: Optional[str] = Field(default=None, max_length=100)
    value: Optional[float] = Field(default=None, allow_inf_nan=False)
    unit: Optional[str] = Field(default=None, max_length=50)
    reference_range: Optional[str] = Field(default=None, max_length=100)
    observation_date: Optional[date] = None


class VitalSigns(BaseModel):
    vital_sign_id: Optional[str] = None
    blood_pressure: Optional[str] = Field(default=None, max_length=50)
    weight_unit: Optional[str] = Field(default=None, max_length=20)
    height_unit: Optional[str] = Field(default=None, max_length=20)
    heart_rate: Optional[float] = Field(default=None, allow_inf_nan=False)
    temperature: Optional[float] = Field(default=None, allow_inf_nan=False)
    respiratory_rate: Optional[float] = Field(default=None, allow_inf_nan=False)
    spo2: Optional[float] = Field(default=None, allow_inf_nan=False)
    weight: Optional[float] = Field(default=None, allow_inf_nan=False)
    height: Optional[float] = Field(default=None, allow_inf_nan=False)
    vital_date: Optional[date] = None


class Procedure(BaseModel):
    procedure_id: Optional[str] = None
    procedure: Optional[str] = Field(default=None, max_length=255)
    code: Optional[str] = Field(default=None, max_length=100)
    procedure_date: Optional[date] = None
    status: Optional[str] = Field(default=None, max_length=50)


class Allergy(BaseModel):
    allergy_id: Optional[str] = None
    allergen: Optional[str] = Field(default=None, max_length=255)
    reaction: Optional[str] = None
    severity: Optional[str] = Field(default=None, max_length=50)
    status: Optional[str] = Field(default=None, max_length=50)


class CommonPatient(BaseModel):
    source_patient_id: str = Field(min_length=1, max_length=100)
    concord_patient_id: Optional[str] = None

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    middle_name: Optional[str] = Field(default=None, max_length=100)

    date_of_birth: date | None = None
    gender: str = Field(min_length=1, max_length=30)

    phone: Optional[str] = Field(default=None, max_length=30)
    email: Optional[str] = Field(default=None, max_length=255)
    address: Optional[str] = Field(default=None, max_length=500)
    postal_code: Optional[str] = Field(default=None, max_length=20)
    marital_status: Optional[str] = Field(default=None, max_length=30)

    encounters: list[Encounter] = Field(default_factory=list)
    conditions: list[Condition] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    observations: list[Observation] = Field(default_factory=list)
    vital_signs: list[VitalSigns] = Field(default_factory=list)
    procedures: list[Procedure] = Field(default_factory=list)
    allergies: list[Allergy] = Field(default_factory=list)

    @field_validator(
        "source_patient_id",
        "first_name",
        "last_name",
        "gender",
        mode="before",
    )
    @classmethod
    def strip_required_text(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value