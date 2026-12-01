from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.database import get_db
from app.core.security import get_current_active_user, require_roles
from app.models.user import User
from app.schemas.ingestion import IngestionResponse
from app.services.ingestion import (
    MAX_UPLOAD_BYTES,
    IngestionInputError,
    IngestionPersistenceError,
    ingest_upload,
)


router = APIRouter(
    prefix="/ingestion",
    tags=["Ingestion"],
    dependencies=[
        Depends(
            require_roles("Administrator", "Interoperability Operator")
        )
    ],
)


@router.post("/", response_model=IngestionResponse)
def ingest_file(
    file: UploadFile = File(...),
    source_system: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
) -> IngestionResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="A filename is required.")

    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The upload exceeds the 5 MB limit.")

    actor = getattr(current_user, "email", None) or str(getattr(current_user, "id", "system"))

    try:
        response = ingest_upload(
            db,
            file_name=file.filename.replace("\\", "/").rsplit("/", 1)[-1],
            content=content,
            source_system=source_system,
        )
        processed = response["processed_records"] if isinstance(response, dict) else response.processed_records
        skipped = response["skipped_records"] if isinstance(response, dict) else response.skipped_records
        rejected = response["rejected_records"] if isinstance(response, dict) else response.rejected_records
        src = response["source_system"] if isinstance(response, dict) else response.source_system
        action = (
            "INGESTION_DUPLICATE_ONLY"
            if processed == 0 and skipped > 0
            else "INGESTION_COMPLETED"
        )
        record_audit_event(
            user=actor,
            action=action,
            resource=f"source:{src}",
            category="Record change",
            result="Success",
            details={
                "source_system": src,
                "processed_records": processed,
                "skipped_records": skipped,
                "rejected_records": rejected,
            },
            db=db,
        )
        return response
    except IngestionInputError as exc:
        record_audit_event(
            user=actor,
            action="INGESTION_FAILED",
            resource=f"source:{source_system}",
            category="Record change",
            result="Failed",
            details={"source_system": source_system, "status_code": exc.status_code},
            db=db,
        )
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from None
    except IngestionPersistenceError as exc:
        record_audit_event(
            user=actor,
            action="INGESTION_FAILED",
            resource=f"source:{source_system}",
            category="Record change",
            result="Failed",
            details={"source_system": source_system, "status_code": 500},
            db=db,
        )
        raise HTTPException(status_code=500, detail=str(exc)) from None
