from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SupportedTargetSystem = Literal["SNOMED CT", "LOINC", "ICD-10", "RxNorm", "UCUM"]
MappingStatus = Literal["unmapped", "pending", "approved", "corrected", "rejected"]
ValidationStatus = Literal["unvalidated", "validated", "unmapped", "rejected"]
MappingDomain = Literal[
    "Condition", "Lab", "Medication", "Procedure", "Allergy", "VitalSign"
]


class TerminologyMappingCreate(BaseModel):
    source_system: str = Field(..., min_length=1, max_length=100)
    source_code: str = Field(..., min_length=1, max_length=100)
    source_display: str | None = Field(default=None, max_length=255)
    domain: MappingDomain = "Condition"
    target_system: SupportedTargetSystem | None = None
    target_code: str | None = Field(default=None, max_length=100)
    target_display: str | None = Field(default=None, max_length=255)
    mapping_status: MappingStatus = "pending"
    mapping_method: str = Field(default="manual", max_length=50)
    confidence: float | None = Field(default=None, ge=0.0, le=100.0)
    notes: str | None = None


class TerminologyMappingUpdate(BaseModel):
    source_display: str | None = Field(default=None, max_length=255)
    target_system: SupportedTargetSystem | None = None
    target_code: str | None = Field(default=None, max_length=100)
    target_display: str | None = Field(default=None, max_length=255)
    mapping_status: MappingStatus | None = None
    mapping_method: str | None = Field(default=None, max_length=50)
    confidence: float | None = Field(default=None, ge=0.0, le=100.0)
    notes: str | None = None


class TerminologyValidationRequest(BaseModel):
    notes: str | None = None


class TerminologyMappingHistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    mapping_id: str
    action: str
    previous_status: str | None
    new_status: str
    previous_target_system: str | None
    previous_target_code: str | None
    new_target_system: str | None
    new_target_code: str | None
    validation_status: str
    notes: str | None
    changed_by: str
    changed_at: datetime


class TerminologyMappingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    source_system: str
    source_code: str
    source_display: str | None
    domain: str
    target_system: str | None
    target_code: str | None
    target_display: str | None
    mapping_status: str
    mapping_method: str
    validation_status: str
    confidence: float | None
    notes: str | None
    created_by: str
    updated_by: str
    created_at: datetime
    updated_at: datetime


class UnmappedCodeItem(BaseModel):
    source_system: str
    source_code: str
    source_display: str | None
    domain: str
    occurrence_count: int
