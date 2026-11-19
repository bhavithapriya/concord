from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.core.database import get_db
from backend.app.schemas.ingestion import IngestionResponse
from backend.app.services.data_ingestion import (
    load_hospital_a,
    load_hospital_b,
    normalize_hospital_a,
    normalize_hospital_b,
    validate_hospital_a_records,
    validate_hospital_b_records,
)
from backend.app.services.patient_ingestion import ingest_source_patients


router = APIRouter(
    prefix="/ingestion",
    tags=["Ingestion"],
)


@router.post("/hospital-a", response_model=IngestionResponse)
def ingest_hospital_a(db: Session = Depends(get_db)):
    records = validate_hospital_a_records(
        normalize_hospital_a(load_hospital_a())
    )
    return ingest_source_patients(db, "hospital_a", records)


@router.post("/hospital-b", response_model=IngestionResponse)
def ingest_hospital_b(db: Session = Depends(get_db)):
    records = validate_hospital_b_records(
        normalize_hospital_b(load_hospital_b())
    )
    return ingest_source_patients(db, "hospital_b", records)
