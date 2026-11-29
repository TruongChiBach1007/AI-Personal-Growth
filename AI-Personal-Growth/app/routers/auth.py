import json
import secrets
from datetime import timedelta
from typing import Optional
from urllib.parse import urlencode
from app.schemas import APIResponse, UserRegister, UserLogin, UserProfileUpdate, OnboardingRequest
import httpx
import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy import func
from sqlmodel import Session, select
from app.core.config import settings
from app.core.db import get_session
from app.core.security import get_password_hash, verify_password, create_access_token, get_current_user
from app.models import User, LifeAudit, Pillar
from app.schemas import APIResponse, UserRegister, UserLogin, UserProfileUpdate

router = APIRouter(prefix="/auth", tags=["1. Auth & Profile"])
def _user_public(user: User, session: Optional[Session] = None) -> dict:
    """Thông tin người dùng trả về cho client, gồm cả kết quả khảo sát cá nhân hóa & ưu tiên Life Audit."""
    pillar_priorities = []
    if session is not None and user.id is not None:
        audits = session.exec(
            select(LifeAudit)
            .where(LifeAudit.user_id == user.id)
            .order_by(LifeAudit.created_at.desc(), LifeAudit.id.desc())
        ).all()
        seen_pids = set()
        pillars_by_id = {p.id: p.name for p in session.exec(select(Pillar)).all()}
        for a in audits:
            if a.pillar_id not in seen_pids:
                seen_pids.add(a.pillar_id)
                pillar_priorities.append({
                    "pillar_id": a.pillar_id,
                    "pillar_name": pillars_by_id.get(a.pillar_id, f"Trụ cột #{a.pillar_id}"),
                    "score": a.score,
                    "priority_group": a.priority_group,
                    "current_state": a.current_state,
                    "gap": a.gap,
                })
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "timezone": user.timezone,
        "free_hours_per_day": user.free_hours_per_day,
        "rest_days": json.loads(user.rest_days_json or "[6]"),
        "telegram_chat_id": user.telegram_chat_id,
        "occupation": user.occupation,
        "main_goal": user.main_goal,
        "interests": json.loads(user.interests_json or "[]"),
        "health_status": user.health_status,
        "health_note": user.health_note,
        "onboarding_completed": user.onboarding_completed,
        "pillar_priorities": pillar_priorities,
    }

@router.post("/register", response_model=APIResponse)
def register(payload: UserRegister, session: Session = Depends(get_session)):
    existing = session.exec(select(User).where(User.email == payload.email)).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email đã được đăng ký")
    user = User(
        email=payload.email,
        full_name=payload.full_name,
        hashed_password=get_password_hash(payload.password),onboarding_completed=False,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    token = create_access_token({"sub": str(user.id), "email": user.email})
    return APIResponse(data={
        "access_token": token,
        "token_type": "bearer",
        "user": _user_public(user),
    }
    )

@router.post("/login", response_model=APIResponse)
def login(payload: UserLogin, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.email == payload.email)).first()
    if not user or not user.hashed_password or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Email hoặc mật khẩu không đúng")
    token = create_access_token({"sub": str(user.id), "email": user.email})
    return APIResponse(data={
        "access_token": token,
        "token_type": "bearer",
        "user": _user_public(user, session),
    })

@router.get("/me", response_model=APIResponse)
def get_me(session: Session = Depends(get_session), current_user: User = Depends(get_current_user)):
    return APIResponse(data={
        **_user_public(current_user, session),
        "telegram_link_code": current_user.telegram_link_code,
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

@router.post("/onboarding", response_model=APIResponse)
def complete_onboarding(
    payload: OnboardingRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Lưu kết quả khảo sát cá nhân hóa + Life Audit 4 trụ cột ngay lần đầu đăng nhập."""
    current_user.occupation = payload.occupation.strip()
    current_user.main_goal = payload.main_goal.strip()
    current_user.interests_json = json.dumps(
        [i.strip() for i in payload.interests if i and i.strip()], ensure_ascii=False
    )
    current_user.health_status = payload.health_status
    current_user.health_note = (payload.health_note or "").strip() or None
    if payload.free_hours_per_day is not None:
        current_user.free_hours_per_day = payload.free_hours_per_day
    if payload.rest_days is not None:
        current_user.rest_days_json = json.dumps(payload.rest_days)
    current_user.onboarding_completed = True
    session.add(current_user)

    if payload.pillar_audits:
        for item in payload.pillar_audits:
            session.add(
                LifeAudit(
                    user_id=current_user.id,
                    pillar_id=item.pillar_id,
                    score=item.score,
                    current_state=item.current_state.strip(),
                    gap=item.gap.strip(),
                    priority_group=item.priority_group,
                )
            )

    session.commit()
    session.refresh(current_user)
    return APIResponse(data=_user_public(current_user, session))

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
GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GOOGLE_STATE_PURPOSE = "google_oauth_state"
def _redirect_to_frontend(params: dict) -> RedirectResponse:
    base = settings.FRONTEND_URL.rstrip("/")
    return RedirectResponse(f"{base}/Auth?{urlencode(params)}", status_code=302)


@router.get("/google/login")
def google_login():
    """Chuyển hướng người dùng sang trang đăng nhập của Google."""
    if not settings.GOOGLE_CLIENT_ID or not settings.GOOGLE_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chưa cấu hình đăng nhập Google trên máy chủ",
        )
    # State được ký bằng JWT, sống 10 phút: chống CSRF mà không cần lưu session phía server.
    state = create_access_token(
        {"purpose": GOOGLE_STATE_PURPOSE, "nonce": secrets.token_urlsafe(16)},
        expires_delta=timedelta(minutes=10),
    )
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return RedirectResponse(f"{GOOGLE_AUTH_URL}?{urlencode(params)}", status_code=302)


@router.get("/google/callback")
def google_callback(
    code: Optional[str] = None,
    state: Optional[str] = None,
    error: Optional[str] = None,
    session: Session = Depends(get_session),
):
    """Google gọi lại sau khi người dùng đồng ý. Đổi code lấy thông tin và cấp JWT."""
    if error or not code:
        return _redirect_to_frontend({"google_error": error or "missing_code"})

    # Kiểm tra state: phải do chính server ký và chưa hết hạn
    try:
        payload = jwt.decode(state or "", settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("purpose") != GOOGLE_STATE_PURPOSE:
            raise jwt.PyJWTError("wrong state purpose")
    except jwt.PyJWTError:
        return _redirect_to_frontend({"google_error": "invalid_state"})

    # Đổi authorization code lấy access token của Google, rồi lấy thông tin người dùng
    try:
        with httpx.Client(timeout=15) as client:
            token_res = client.post(
                GOOGLE_TOKEN_URL,
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            token_res.raise_for_status()
            google_access_token = token_res.json()["access_token"]

            info_res = client.get(
                GOOGLE_USERINFO_URL,
                headers={"Authorization": f"Bearer {google_access_token}"},
            )
            info_res.raise_for_status()
            info = info_res.json()
    except (httpx.HTTPError, KeyError, ValueError):
        return _redirect_to_frontend({"google_error": "exchange_failed"})

    email = (info.get("email") or "").strip().lower()
    if not email or not info.get("email_verified"):
        return _redirect_to_frontend({"google_error": "email_not_verified"})

    # Tìm user theo email (không phân biệt hoa thường); chưa có thì tạo mới
    user = session.exec(select(User).where(func.lower(User.email) == email)).first()
    if not user:
        # Tài khoản Google không có mật khẩu: gán hash ngẫu nhiên, không ai biết
        user = User(
            email=email,
            full_name=(info.get("name") or email.split("@")[0])[:150],
            hashed_password=get_password_hash(secrets.token_urlsafe(32)),
            onboarding_completed=False,
        )
        session.add(user)
        session.commit()
        session.refresh(user)

    token = create_access_token({"sub": str(user.id), "email": user.email})
    return _redirect_to_frontend({"google_token": token})
