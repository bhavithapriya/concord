from pydantic import BaseModel
from typing import Any
from uuid import UUID


class FhirExchangeResource(BaseModel):
    resourceType: str
    concord_resource_id: str | None = None
    hapi_resource_id: str | None = None
    response: dict[str, Any]


class HapiConversionResponse(BaseModel):
    resource_count: int
    resources: list[FhirExchangeResource]


class FhirConversionResponse(BaseModel):
    concord_patient_id: UUID
    hapi_patient_id: str
    resource_count: int
    resources: list[dict[str, Any]]
    hapi: HapiConversionResponse