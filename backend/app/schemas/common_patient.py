from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class Encounter(BaseModel):
    encounter_id: Optional[str] = None
    type: Optional[str] = None
    encounter_date: Optional[date] = None
    reason: Optional[str] = None
    status: Optional[str] = None


class Condition(BaseModel):
    diagnosis: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    onset_date: Optional[date] = None


class Medication(BaseModel):
    medication: Optional[str] = None
    code: Optional[str] = None
    dose: Optional[str] = None
    unit: Optional[str] = None
    route: Optional[str] = None
    frequency: Optional[str] = None
    status: Optional[str] = None


class Observation(BaseModel):
    test: Optional[str] = None
    code: Optional[str] = None
    value: Optional[float] = None
    unit: Optional[str] = None
    reference_range: Optional[str] = None
    observation_date: Optional[date] = None


class VitalSigns(BaseModel):
    blood_pressure: Optional[str] = None
    heart_rate: Optional[float] = None
    temperature: Optional[float] = None
    respiratory_rate: Optional[float] = None
    spo2: Optional[float] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    vital_date: Optional[date] = None


class Procedure(BaseModel):
    procedure: Optional[str] = None
    code: Optional[str] = None
    procedure_date: Optional[date] = None
    status: Optional[str] = None


class Allergy(BaseModel):
    allergen: Optional[str] = None
    reaction: Optional[str] = None
    severity: Optional[str] = None
    status: Optional[str] = None


class CommonPatient(BaseModel):
    source_patient_id: str
    concord_patient_id: Optional[str] = None

    first_name: str
    last_name: str
    middle_name: Optional[str] = None

    date_of_birth: Optional[date] = None
    gender: str

    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    postal_code: Optional[str] = None
    marital_status: Optional[str] = None

    encounters: list[Encounter] = Field(default_factory=list)
    conditions: list[Condition] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    observations: list[Observation] = Field(default_factory=list)
    vital_signs: list[VitalSigns] = Field(default_factory=list)
    procedures: list[Procedure] = Field(default_factory=list)
    allergies: list[Allergy] = Field(default_factory=list)