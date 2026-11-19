from fastapi import FastAPI

from backend.app.api.v1.health import router as health_router
from backend.app.api.v1.patients import router as patients_router
from backend.app.api.v1.matching import router as matching_router
from backend.app.api.v1.reviews import router as reviews_router
from backend.app.api.v1.fhir import router as fhir_router
from backend.app.api.v1.ingestion import router as ingestion_router


app = FastAPI(
    title="Concord API",
    description="An AI-Driven Healthcare Data Integration and Interoperability System",
    version="0.1.0",
)


app.include_router(
    health_router,
    prefix="/api/v1",
)

app.include_router(
    patients_router,
    prefix="/api/v1",
)

app.include_router(
    matching_router,
    prefix="/api/v1",
)

app.include_router(
    reviews_router,
    prefix="/api/v1",
)

app.include_router(
    fhir_router,
    prefix="/api/v1",
    tags=["FHIR"],
)

app.include_router(
    ingestion_router,
    prefix="/api/v1",
)