from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import User, Pillar, LifeAudit
from app.schemas import APIResponse, LifeAuditSubmitRequest

router = APIRouter(tags=["2. Pillars & Life Audit"])

@router.get("/pillars", response_model=APIResponse)
def list_pillars(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    pillars = session.exec(
        select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == current_user.id))
    ).all()
    return APIResponse(data=[p.model_dump() for p in pillars])

@router.post("/audit", response_model=APIResponse)
def submit_life_audit(
    payload: LifeAuditSubmitRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    saved_items = []
    strengths = []
    gaps = []
    focus_count = 0

    for item in payload.items:
        pillar = session.get(Pillar, item.pillar_id)
        pillar_name = pillar.name if pillar else f"Trụ cột #{item.pillar_id}"
        audit = LifeAudit(
            user_id=current_user.id,
            pillar_id=item.pillar_id,
            score=item.score,
            current_state=item.current_state,
            gap=item.gap,
            priority_group=item.priority_group
        )
        session.add(audit)
        saved_items.append({
            "pillar_id": item.pillar_id,
            "pillar_name": pillar_name,
            "score": item.score,
            "priority_group": item.priority_group
        })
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
            "Bạn đang chọn quá 2 trụ cột làm 'Trọng tâm' (Focus). Theo nguyên tắc cân bằng linh hoạt, "
            "nên giới hạn 1-2 trụ cột Trọng tâm để tránh quá tải nguồn lực."
        )
    if focus_count == 0:
        warnings.append("Bạn chưa chọn trụ cột 'Trọng tâm' nào cho năm nay.")

    return APIResponse(data={
        "audits": saved_items,
        "summary": {
            "strengths": strengths,
            "gaps_at_risk": gaps,
            "focus_pillars_count": focus_count,
            "warnings": warnings,
            "recommended_daily_budget_hours": current_user.free_hours_per_day
        }
    })
