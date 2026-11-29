from datetime import date, timedelta
from fastapi import APIRouter, Depends
from sqlmodel import Session
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User
from app.schemas import APIResponse
from app.services.capacity import check_user_capacity

router = APIRouter(prefix="/capacity", tags=["7. Capacity Check"])

@router.get("/check", response_model=APIResponse)
def check_capacity_endpoint(
    start_date: date = date.today(),
    days: int = 7,
    additional_daily_minutes: int = 0,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    end_date = start_date + timedelta(days=max(1, days - 1))
    result = check_user_capacity(
        session=session,
        user=current_user,
        start_date=start_date,
        end_date=end_date,
        additional_daily_minutes=additional_daily_minutes
    )
    return APIResponse(data=result)
