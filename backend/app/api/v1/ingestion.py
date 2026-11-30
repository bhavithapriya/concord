from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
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
) -> IngestionResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="A filename is required.")

    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="The upload exceeds the 5 MB limit.")

    try:
        return ingest_upload(
            db,
            file_name=file.filename.replace("\\", "/").rsplit("/", 1)[-1],
            content=content,
            source_system=source_system,
        )
    except IngestionInputError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc),
        ) from None
    except IngestionPersistenceError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from None
