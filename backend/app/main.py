from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.patients import router as patients_router
from app.api.v1.matching import router as matching_router
from app.api.v1.reviews import router as reviews_router
from app.api.v1.fhir import router as fhir_router
from app.api.v1.ingestion import router as ingestion_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.audit import router as audit_router
from app.api.v1.settings import router as settings_router
from app.api.v1.terminology import router as terminology_router
from app.api.v1.hospitals import router as hospitals_router
from app.api.v1.users import router as users_router

app = FastAPI(
    title="Concord API",
    description="An AI-Driven Healthcare Data Integration and Interoperability System",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

# Public — health check (no auth)
app.include_router(health_router, prefix="/api/v1")

# Authentication endpoints
app.include_router(auth_router, prefix="/api/v1")

# Protected routers
app.include_router(patients_router, prefix="/api/v1")
app.include_router(matching_router, prefix="/api/v1")
app.include_router(reviews_router, prefix="/api/v1")
app.include_router(fhir_router, prefix="/api/v1", tags=["FHIR"])
app.include_router(ingestion_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")
app.include_router(audit_router, prefix="/api/v1")
app.include_router(settings_router, prefix="/api/v1")
app.include_router(terminology_router, prefix="/api/v1")
app.include_router(hospitals_router, prefix="/api/v1")
app.include_router(users_router, prefix="/api/v1")
