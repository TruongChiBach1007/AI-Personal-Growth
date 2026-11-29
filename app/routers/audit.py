from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Pillar, LifeAudit
from app.schemas import APIResponse, LifeAuditSubmitRequest, CatalogCreateRequest

router = APIRouter(tags=["2. Catalogs (Pillars) & Optional Audit"])

PRIORITY_WEIGHTS = {"focus": 3.0, "develop": 1.8, "maintain": 0.8}


def compute_pillar_time_budgets(
    pillars: list[Pillar],
    latest_audits_by_pillar: dict[int, LifeAudit],
    free_hours_per_day: float,
) -> list[dict]:
    """Tính toán phân bổ ngân sách thời gian & năng lượng mỗi ngày dựa trên mức độ ưu tiên 4 trụ cột."""
    daily_total_min = max(30, int(round(free_hours_per_day * 60)))
    raw_items = []
    for p in pillars:
        aud = latest_audits_by_pillar.get(p.id)
        pgroup = aud.priority_group if aud else "develop"
        w = PRIORITY_WEIGHTS.get(pgroup, 1.8)
        raw_items.append((p, aud, pgroup, w))

    total_w = sum(x[3] for x in raw_items) or 1.0
    budgets = []
    for p, aud, pgroup, w in raw_items:
        share_pct = round((w / total_w) * 100.0, 1)
        rec_minutes = max(15, int(round((w / total_w) * daily_total_min)))
        budgets.append(
            {
                "pillar_id": p.id,
                "pillar_code": p.code,
                "pillar_name": p.name,
                "score": aud.score if aud else 6,
                "priority_group": pgroup,
                "current_state": aud.current_state if aud else "",
                "gap": aud.gap if aud else "",
                "share_percent": share_pct,
                "recommended_daily_minutes": rec_minutes,
            }
        )
    # Sắp xếp trụ cột Trọng tâm lên đầu
    rank_order = {"focus": 0, "develop": 1, "maintain": 2}
    budgets.sort(key=lambda b: (rank_order.get(b["priority_group"], 1), b["pillar_id"] or 0))
    return budgets


@router.get("/audit/latest", response_model=APIResponse)
def get_latest_life_audit(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """Lấy kết quả đánh giá Life Audit mới nhất của người dùng kèm tỷ trọng phân bổ thời gian AI."""
    pillars = session.exec(
        select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == current_user.id))
    ).all()
    audits = session.exec(
        select(LifeAudit)
        .where(LifeAudit.user_id == current_user.id)
        .order_by(LifeAudit.created_at.desc(), LifeAudit.id.desc())
    ).all()
    latest_by_pid: dict[int, LifeAudit] = {}
    for a in audits:
        if a.pillar_id not in latest_by_pid:
            latest_by_pid[a.pillar_id] = a

    budgets = compute_pillar_time_budgets(pillars, latest_by_pid, current_user.free_hours_per_day)
    return APIResponse(
        data={
            "has_completed_audit": len(latest_by_pid) > 0,
            "free_hours_per_day": current_user.free_hours_per_day,
            "daily_limit_minutes": int(current_user.free_hours_per_day * 60),
            "pillar_budgets": budgets,
        }
    )

@router.get("/pillars", response_model=APIResponse)
def list_catalogs(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Lấy danh sách Catalog phân loại mục tiêu (gồm 4 Catalog mặc định + các Catalog do người dùng tự tạo thêm).
    """
    pillars = session.exec(
        select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == current_user.id))  # noqa: E711
    ).all()
    return APIResponse(data=[p.model_dump() for p in pillars])


@router.post("/pillars", response_model=APIResponse)
def create_custom_catalog(
    payload: CatalogCreateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    """
    Người dùng tự tạo thêm Catalog riêng (VD: 'Dự án Freelance', 'Lập trình AI', 'Ngoại ngữ')
    không bị bó buộc vào 4 trụ cột mặc định.
    """
    clean_code = payload.code.lower().strip()
    existing = session.exec(
        select(Pillar).where(
            (Pillar.user_id == None) | (Pillar.user_id == current_user.id),  # noqa: E711
            Pillar.code == clean_code,
        )
    ).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mã danh mục '{clean_code}' đã tồn tại.",
        )

    new_cat = Pillar(
        user_id=current_user.id,
        code=clean_code,
        name=payload.name.strip(),
        description=payload.description,
    )
    session.add(new_cat)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Mã danh mục '{clean_code}' đã tồn tại.",
        )
    session.refresh(new_cat)
    return APIResponse(data=new_cat.model_dump())


@router.post("/audit", response_model=APIResponse)
def submit_life_audit(
    payload: LifeAuditSubmitRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    saved_items = []
    strengths = []
    gaps = []
    focus_count = 0

    for item in payload.items:
        pillar = session.get(Pillar, item.pillar_id)
        if not pillar or (pillar.user_id is not None and pillar.user_id != current_user.id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Không tìm thấy danh mục Catalog #{item.pillar_id}",
            )

        pillar_name = pillar.name
        audit = LifeAudit(
            user_id=current_user.id,
            pillar_id=item.pillar_id,
            score=item.score,
            current_state=item.current_state,
            gap=item.gap,
            priority_group=item.priority_group,
        )
        session.add(audit)
        saved_items.append(
            {
                "pillar_id": item.pillar_id,
                "pillar_name": pillar_name,
                "score": item.score,
                "priority_group": item.priority_group,
            }
        )
        if item.score >= 7:
            strengths.append(f"{pillar_name} (Điểm: {item.score}/10 - {item.current_state})")
        if item.score <= 4 or item.gap.strip():
            gaps.append(f"{pillar_name} (Điểm: {item.score}/10 - Khoảng trống: {item.gap})")
        if item.priority_group == "focus":
            focus_count += 1

    session.commit()
    warnings = []
    if focus_count > 2:
        warnings.append(
            "Gợi ý: Bạn đang chọn nhiều hơn 2 danh mục Trọng tâm, hãy bật Hard Habit cho những việc thật sự bắt buộc."
        )

    return APIResponse(
        data={
            "audits": saved_items,
            "summary": {
                "strengths": strengths,
                "gaps_at_risk": gaps,
                "focus_pillars_count": focus_count,
                "warnings": warnings,
                "recommended_daily_budget_hours": current_user.free_hours_per_day,
            },
        }
    )