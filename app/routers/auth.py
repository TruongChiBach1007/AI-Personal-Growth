import json
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_password_hash, verify_password, create_access_token, get_current_user
from app.models import User
from app.schemas import APIResponse, UserRegister, UserLogin, UserProfileUpdate

router = APIRouter(prefix="/auth", tags=["1. Auth & Profile"])

@router.post("/register", response_model=APIResponse)
def register(payload: UserRegister, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == payload.email)).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email đã được đăng ký")
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(payload.password)
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    token = create_access_token({"sub": str(user.id), "email": user.email})
    return APIResponse(data={
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "timezone": user.timezone,
            "free_hours_per_day": user.free_hours_per_day,
            "rest_days": json.loads(user.rest_days_json)
        }
    })

@router.post("/login", response_model=APIResponse)
def login(payload: UserLogin, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == payload.email)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email hoặc mật khẩu không đúng")
    token = create_access_token({"sub": str(user.id), "email": user.email})
    return APIResponse(data={
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "timezone": user.timezone,
            "free_hours_per_day": user.free_hours_per_day,
            "rest_days": json.loads(user.rest_days_json),
            "telegram_chat_id": user.telegram_chat_id
        }
    })

@router.get("/me", response_model=APIResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return APIResponse(data={
        "id": current_user.id,
        "email": current_user.email,
        "full_name": current_user.full_name,
        "timezone": current_user.timezone,
        "free_hours_per_day": current_user.free_hours_per_day,
        "rest_days": json.loads(current_user.rest_days_json),
        "telegram_chat_id": current_user.telegram_chat_id,
        "telegram_link_code": current_user.telegram_link_code
    })

@router.put("/me", response_model=APIResponse)
def update_profile(
    payload: UserProfileUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.timezone is not None:
        current_user.timezone = payload.timezone
    if payload.free_hours_per_day is not None:
        current_user.free_hours_per_day = payload.free_hours_per_day
    if payload.rest_days is not None:
        current_user.rest_days_json = json.dumps(payload.rest_days)
    session.add(current_user)
    session.commit()
    session.refresh(current_user)
    return APIResponse(data={
        "id": current_user.id,
        "full_name": current_user.full_name,
        "timezone": current_user.timezone,
        "free_hours_per_day": current_user.free_hours_per_day,
        "rest_days": json.loads(current_user.rest_days_json)
    })

@router.post("/telegram-link-code", response_model=APIResponse)
def generate_telegram_code(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    code = secrets.token_hex(3).upper()
    current_user.telegram_link_code = code
    session.add(current_user)
    session.commit()
    return APIResponse(data={
        "telegram_link_code": code,
        "instruction": f"Mở Telegram Bot và gửi lệnh: /start {code}"
    })
