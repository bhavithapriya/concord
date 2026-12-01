from datetime import date

from fastapi import APIRouter, Depends, Query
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
def dashboard_summary(
    start_date: date | None = Query(default=None),
    end_date: date | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """
    Retrieve aggregated Concord dashboard statistics.
    """
    if start_date is None and end_date is None:
        return get_dashboard_summary(db)
    return get_dashboard_summary(db, start_date=start_date, end_date=end_date)