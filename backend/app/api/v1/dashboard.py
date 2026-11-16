from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.services.dashboard_service import get_dashboard_summary


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"],
    dependencies=[Depends(get_current_active_user)],
)


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    """
    Retrieve aggregated Concord dashboard statistics.
    """
    return get_dashboard_summary(db)