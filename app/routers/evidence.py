import json
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlmodel import Session
from app import crud
from app.core.db import get_session
from app.core.security import get_current_user
from app.core.config import settings
from app.models import User, Task, Evidence
from app.schemas import APIResponse, EvidenceAppealRequest
from app.services.vision import compute_sha256, analyze_evidence_with_ai, decide_evidence_status
from app.services.progress import recalculate_goal_tree_progress

router = APIRouter(prefix="/evidence", tags=["6. Evidence & AI Vision"])


@router.post("/upload", response_model=APIResponse)
async def upload_evidence(
    task_id: str = Form(...),
    evidence_type: str = Form("image"),  # image | document | link | note
    text_or_url: Optional[str] = Form(None),
    task_title: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    is_db_task = task_id.strip().isdigit()
    task = None
    if is_db_task:
        task = session.get(Task, int(task_id.strip()))
        if not task or task.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nhiệm vụ"
            )
    else:
        from types import SimpleNamespace
        task = SimpleNamespace(
            id=task_id,
            title=(task_title or "Nhiệm vụ trong ngày").strip(),
            target_value=1.0,
            unit="lần",
        )

    file_bytes: Optional[bytes] = None
    file_hash: Optional[str] = None
    filename: Optional[str] = None
    mime_type: Optional[str] = None

    if file is not None:
        file_bytes = await file.read()
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if len(file_bytes) > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"Dung lượng file vượt quá giới hạn {settings.MAX_UPLOAD_SIZE_MB}MB",
            )
        file_hash = compute_sha256(file_bytes)
        filename = file.filename
        mime_type = file.content_type

        # Chống nộp trùng ảnh trên phạm vi toàn bộ tài khoản user (chỉ kiểm tra cho DB task)
        if is_db_task:
            duplicate = crud.evidence.get_by_user_and_hash(session, current_user.id, file_hash)
            if duplicate:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ảnh bằng chứng này đã được sử dụng trước đó (trùng mã băm SHA-256). Vui lòng tải lên bằng chứng mới.",
                )

    analysis = analyze_evidence_with_ai(
        task=task,
        evidence_type=evidence_type,
        file_bytes=file_bytes,
        mime_type=mime_type,
        text_or_url=text_or_url,
        filename=filename,
    )

    ev_status = decide_evidence_status(
        confidence=analysis.ai_confidence,
        is_relevant=analysis.is_relevant,
        is_anomaly_or_blurry=analysis.is_anomaly_or_blurry,
    )

    if not is_db_task:
        return APIResponse(
            data={
                "evidence_id": None,
                "task_id": task_id,
                "status": ev_status,
                "ai_confidence": analysis.ai_confidence,
                "extracted_data": analysis.extracted_data,
                "reasoning": analysis.reasoning,
                "updated_parent_goals_progress": {},
            }
        )

    ev = Evidence(
        user_id=current_user.id,
        task_id=task.id,
        evidence_type=evidence_type,
        file_path_or_url=filename or (text_or_url or "inline_note"),
        file_hash=file_hash,
        ai_extracted_json=json.dumps(analysis.extracted_data, ensure_ascii=False),
        ai_confidence=analysis.ai_confidence,
        status=ev_status,
    )
    session.add(ev)

    updated_goals = {}
    if ev_status == "accepted":
        task.status = "completed"
        task.completed_value = task.target_value
        session.add(task)
        session.commit()
        session.refresh(ev)
        updated_goals = recalculate_goal_tree_progress(
            session,
            task.goal_id,
            task_id=task.id,
            source="ai_vision",
            note=f"AI Vision duyệt bằng chứng #{ev.id} (độ tin cậy {ev.ai_confidence:.2f})",
        )
    else:
        session.commit()
        session.refresh(ev)

    return APIResponse(
        data={
            "evidence_id": ev.id,
            "task_id": task.id,
            "status": ev.status,
            "ai_confidence": ev.ai_confidence,
            "extracted_data": analysis.extracted_data,
            "reasoning": analysis.reasoning,
            "updated_parent_goals_progress": updated_goals,
        }
    )


@router.post("/{evidence_id}/appeal", response_model=APIResponse)
def appeal_or_supplement_evidence(
    evidence_id: int,
    payload: EvidenceAppealRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    ev = crud.evidence.submit_appeal(
        session,
        evidence_id=evidence_id,
        user_id=current_user.id,
        appeal_note=payload.appeal_note,
        new_status="accepted",
    )
    if not ev:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy bản ghi bằng chứng",
        )

    task = session.get(Task, ev.task_id)
    updated_goals = {}
    if task:
        task.status = "completed"
        task.completed_value = (
            payload.override_value if payload.override_value is not None else task.target_value
        )
        session.add(task)
        session.commit()
        updated_goals = recalculate_goal_tree_progress(
            session,
            task.goal_id,
            task_id=task.id,
            source="ai_vision",
            note=f"Khiếu nại/bổ sung bằng chứng #{ev.id}: {payload.appeal_note}",
        )

    return APIResponse(
        data={
            "evidence_id": ev.id,
            "status": ev.status,
            "appeal_flag": ev.appeal_flag,
            "appeal_note": ev.appeal_note,
            "updated_parent_goals_progress": updated_goals,
        }
    )