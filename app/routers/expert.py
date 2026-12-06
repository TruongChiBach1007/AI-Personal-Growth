"""
Router cung cấp API cho:
1. Chuyên gia AI theo 4 Trụ cột (Pillar Expert Personas & Interactive Discovery Boxchat)
2. Nguồn tài liệu tham khảo kiểu NotebookLM (Upload PDF/DOCX/TXT, gắn Link YouTube/Web, bật/tắt nguồn)
"""
import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlmodel import Session, select

from app.core.config import settings
from app.core.db import get_session
from app.core.security import get_current_user
from app.models import (
    ExpertChatMessage,
    ExpertChatSession,
    KnowledgeSource,
    Pillar,
    User,
)
from app.schemas import (
    APIResponse,
    ExpertChatTurnRequest,
    ExpertSessionCreateRequest,
    KnowledgeLinkRequest,
    KnowledgeToggleRequest,
)
from app.services.expert_coach import (
    build_user_personalization_snapshot,
    build_welcome_message,
    execute_expert_chat_turn,
    resolve_pillar_persona,
)
from app.services.knowledge import (
    _count_words,
    build_text_chunks,
    extract_from_docx_bytes,
    extract_from_pdf_bytes,
    extract_from_plain_bytes,
    extract_from_web_url,
    extract_from_youtube_url,
    summarize_source_with_ai,
)

router = APIRouter(
    prefix="/expert",
    tags=["6. Pillar Expert AI Coach & NotebookLM Knowledge Sources"],
)


def _serialize_source(src: KnowledgeSource) -> dict:
    try:
        key_points = json.loads(src.key_points_json or "[]")
    except Exception:
        key_points = []
    return {
        "id": src.id,
        "pillar_id": src.pillar_id,
        "source_type": src.source_type,
        "title": src.title,
        "source_url_or_name": src.source_url_or_name,
        "summary": src.summary,
        "key_points": key_points,
        "word_count": src.word_count,
        "is_active": src.is_active,
        "created_at": src.created_at.isoformat() if src.created_at else None,
    }


def _serialize_message(msg: ExpertChatMessage) -> dict:
    try:
        citations = json.loads(msg.citations_json or "[]")
    except Exception:
        citations = []
    try:
        meta = json.loads(msg.follow_up_questions_json or "{}")
        if isinstance(meta, list):
            follow_ups, quick_replies, discovery_form, readiness, stage, eng = meta, [], [], 0, "discovering", ""
        else:
            follow_ups = meta.get("follow_up_questions", [])
            quick_replies = meta.get("quick_replies", [])
            discovery_form = meta.get("discovery_form", [])
            readiness = meta.get("readiness_score", 0)
            stage = meta.get("discovery_stage", "discovering")
            eng = meta.get("engine_used", "")
    except Exception:
        follow_ups, quick_replies, discovery_form, readiness, stage, eng = [], [], [], 0, "discovering", ""

    return {
        "id": msg.id,
        "role": msg.role,
        "content": msg.content,
        "citations": citations,
        "discovery_form": discovery_form,
        "follow_up_questions": follow_ups,
        "quick_replies": quick_replies,
        "readiness_score": readiness,
        "discovery_stage": stage,
        "engine_used": eng,
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    }


# ==========================================================
# 1. DANH SÁCH CHUYÊN GIA 4 TRỤ CỘT & NGỮ CẢNH CÁ NHÂN HÓA
# ==========================================================
@router.get("/personas", response_model=APIResponse)
def list_pillar_expert_personas(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    pillars = session.exec(
        select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == current_user.id))
    ).all()

    items = []
    for p in pillars:
        persona = resolve_pillar_persona(p)
        snapshot = build_user_personalization_snapshot(session, current_user, p.id)
        sources_count = len(
            session.exec(
                select(KnowledgeSource).where(
                    KnowledgeSource.user_id == current_user.id,
                    KnowledgeSource.pillar_id == p.id,
                    KnowledgeSource.is_active == True,
                )
            ).all()
        )
        items.append(
            {
                "pillar_id": p.id,
                "pillar_code": p.code,
                "pillar_name": p.name,
                "pillar_description": p.description,
                "expert_title": persona["expert_title"],
                "expert_role_badge": persona["expert_role_badge"],
                "icon": persona["icon"],
                "accent_bg": persona["accent_bg"],
                "accent_color": persona["accent_color"],
                "tagline": persona["tagline"],
                "starter_prompts": persona["starter_prompts"],
                "quick_replies": persona.get("quick_replies", []),
                "active_sources_count": sources_count,
                "user_snapshot": snapshot,
            }
        )
    return APIResponse(data=items)


# ==========================================================
# 2. QUẢN LÝ TÀI LIỆU THAM KHẢO KIỂU NOTEBOOKLM (PDF/DOCX/YOUTUBE/WEB)
# ==========================================================
@router.get("/sources", response_model=APIResponse)
def list_knowledge_sources(
    pillar_id: Optional[int] = None,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    stmt = select(KnowledgeSource).where(KnowledgeSource.user_id == current_user.id)
    if pillar_id is not None:
        stmt = stmt.where(KnowledgeSource.pillar_id == pillar_id)
    stmt = stmt.order_by(KnowledgeSource.created_at.desc(), KnowledgeSource.id.desc())
    sources = session.exec(stmt).all()
    return APIResponse(data=[_serialize_source(s) for s in sources])


@router.post("/sources/upload", response_model=APIResponse)
async def upload_knowledge_file(
    pillar_id: int = Form(...),
    file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    raw_bytes = await file.read()
    max_bytes = max(15, settings.MAX_UPLOAD_SIZE_MB * 3) * 1024 * 1024  # Cho phép PDF/DOCX tới 15MB+
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Kích thước tài liệu vượt quá giới hạn cho phép ({max_bytes // (1024 * 1024)}MB).",
        )

    filename = (file.filename or "tai_lieu_dinh_kem").strip()
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    if ext == "pdf":
        src_type = "pdf"
        content_text, chunks = extract_from_pdf_bytes(raw_bytes, filename)
    elif ext in {"docx", "doc"}:
        src_type = "docx"
        content_text, chunks = extract_from_docx_bytes(raw_bytes, filename)
    elif ext in {"txt", "md", "markdown", "csv", "json"}:
        src_type = "text"
        content_text, chunks = extract_from_plain_bytes(raw_bytes)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Định dạng chưa hỗ trợ. Vui lòng tải file PDF, DOCX, TXT, MD hoặc CSV.",
        )

    title, summary, key_points = summarize_source_with_ai(filename, content_text, src_type)
    new_src = KnowledgeSource(
        user_id=current_user.id,
        pillar_id=pillar_id,
        source_type=src_type,
        title=title,
        source_url_or_name=filename,
        content_text=content_text,
        summary=summary,
        key_points_json=json.dumps(key_points, ensure_ascii=False),
        chunks_json=json.dumps(chunks, ensure_ascii=False),
        word_count=_count_words(content_text),
        is_active=True,
    )
    session.add(new_src)
    session.commit()
    session.refresh(new_src)
    return APIResponse(data=_serialize_source(new_src))


@router.post("/sources/link", response_model=APIResponse)
def add_knowledge_link_or_note(
    payload: KnowledgeLinkRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    target = payload.url_or_title.strip()
    inferred_type = payload.source_type
    if "youtube.com" in target.lower() or "youtu.be" in target.lower():
        inferred_type = "youtube"

    try:
        if inferred_type == "youtube":
            raw_title, content_text, chunks = extract_from_youtube_url(target, extra_notes=payload.raw_text)
        elif inferred_type == "web":
            raw_title, content_text, chunks = extract_from_web_url(target, extra_notes=payload.raw_text)
        else:
            raw_title = target[:200]
            content_text = (payload.raw_text or "").strip()
            if not content_text:
                raise ValueError("Vui lòng nhập nội dung ghi chú hoặc tài liệu văn bản.")
            chunks = build_text_chunks(content_text, default_prefix="Ghi chú")
    except ValueError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Không thể đọc nội dung từ nguồn này: {exc}",
        )

    title, summary, key_points = summarize_source_with_ai(raw_title, content_text, inferred_type)
    new_src = KnowledgeSource(
        user_id=current_user.id,
        pillar_id=payload.pillar_id,
        source_type=inferred_type,
        title=title,
        source_url_or_name=target,
        content_text=content_text,
        summary=summary,
        key_points_json=json.dumps(key_points, ensure_ascii=False),
        chunks_json=json.dumps(chunks, ensure_ascii=False),
        word_count=_count_words(content_text),
        is_active=True,
    )
    session.add(new_src)
    session.commit()
    session.refresh(new_src)
    return APIResponse(data=_serialize_source(new_src))


@router.patch("/sources/{source_id}/toggle", response_model=APIResponse)
def toggle_knowledge_source(
    source_id: int,
    payload: KnowledgeToggleRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    src = session.get(KnowledgeSource, source_id)
    if not src or src.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nguồn tài liệu.")
    src.is_active = payload.is_active
    session.add(src)
    session.commit()
    session.refresh(src)
    return APIResponse(data=_serialize_source(src))


@router.delete("/sources/{source_id}", response_model=APIResponse)
def delete_knowledge_source(
    source_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    src = session.get(KnowledgeSource, source_id)
    if not src or src.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy nguồn tài liệu.")
    session.delete(src)
    session.commit()
    return APIResponse(data={"deleted_id": source_id})


# ==========================================================
# 3. PHIÊN HỘI THOẠI BOXCHAT TƯ VẤN & KHAI THÁC THÔNG TIN
# ==========================================================
@router.get("/sessions", response_model=APIResponse)
def list_expert_sessions(
    pillar_id: Optional[int] = None,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    stmt = select(ExpertChatSession).where(ExpertChatSession.user_id == current_user.id)
    if pillar_id is not None:
        stmt = stmt.where(ExpertChatSession.pillar_id == pillar_id)
    stmt = stmt.order_by(ExpertChatSession.updated_at.desc(), ExpertChatSession.id.desc())
    rows = session.exec(stmt).all()
    return APIResponse(
        data=[
            {
                "id": r.id,
                "pillar_id": r.pillar_id,
                "title": r.title,
                "has_draft": bool(r.latest_draft_json),
                "updated_at": r.updated_at.isoformat() if r.updated_at else None,
            }
            for r in rows[:20]
        ]
    )


@router.post("/sessions", response_model=APIResponse)
def create_expert_session(
    payload: ExpertSessionCreateRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    pillar = session.get(Pillar, payload.pillar_id) or Pillar(
        id=payload.pillar_id, code="intellect", name="Trụ cột cá nhân"
    )
    persona = resolve_pillar_persona(pillar)
    snapshot = build_user_personalization_snapshot(session, current_user, payload.pillar_id)
    active_src_count = len(
        session.exec(
            select(KnowledgeSource).where(
                KnowledgeSource.user_id == current_user.id,
                KnowledgeSource.pillar_id == payload.pillar_id,
                KnowledgeSource.is_active == True,
            )
        ).all()
    )

    is_free_chat = (payload.title or "").strip().lower() == "chat tự do"
    init_ctx = {"chat_mode": "free"} if is_free_chat else {}

    chat_session = ExpertChatSession(
        user_id=current_user.id,
        pillar_id=payload.pillar_id,
        title=(payload.title or f"Tư vấn cùng {persona['expert_title']}")[:200],
        extracted_context_json=json.dumps(init_ctx, ensure_ascii=False),
    )
    session.add(chat_session)
    session.flush()

    if is_free_chat:
        welcome_md = (
            "Xin chào! Mình là **Trợ lý AI đa năng**. "
            "Bạn muốn hỏi đáp, trao đổi hay nhờ hỗ trợ về bất kỳ chủ đề nào (học tập, công việc, sức khỏe, kỹ năng, đời sống...) cứ nhắn trực tiếp nhé!"
        )
        welcome_meta = {
            "follow_up_questions": [],
            "quick_replies": [],
            "readiness_score": 0,
            "discovery_stage": "free_chat",
        }
    else:
        welcome_md = build_welcome_message(pillar, persona, snapshot, active_src_count)
        welcome_meta = {
            "follow_up_questions": [],
            "quick_replies": persona["starter_prompts"][:3],
            "readiness_score": 15,
            "discovery_stage": "discovering",
        }
    first_msg = ExpertChatMessage(
        session_id=chat_session.id,
        role="assistant",
        content=welcome_md,
        citations_json="[]",
        follow_up_questions_json=json.dumps(welcome_meta, ensure_ascii=False),
    )
    session.add(first_msg)
    session.commit()
    session.refresh(chat_session)
    session.refresh(first_msg)

    return APIResponse(
        data={
            "session_id": chat_session.id,
            "pillar_id": chat_session.pillar_id,
            "title": chat_session.title,
            "extracted_context": init_ctx,
            "latest_draft": None,
            "capacity_warning": None,
            "messages": [_serialize_message(first_msg)],
        }
    )


@router.get("/sessions/{session_id}", response_model=APIResponse)
def get_expert_session_detail(
    session_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    chat_session = session.get(ExpertChatSession, session_id)
    if not chat_session or chat_session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy phiên tư vấn.")

    msgs = session.exec(
        select(ExpertChatMessage)
        .where(ExpertChatMessage.session_id == session_id)
        .order_by(ExpertChatMessage.created_at.asc(), ExpertChatMessage.id.asc())
    ).all()

    try:
        extracted_ctx = json.loads(chat_session.extracted_context_json or "{}")
    except Exception:
        extracted_ctx = {}

    latest_draft = None
    capacity_warning = None
    draft_dates = {}
    if chat_session.latest_draft_json:
        try:
            bundle = json.loads(chat_session.latest_draft_json)
            latest_draft = bundle.get("draft")
            capacity_warning = bundle.get("capacity_warning")
            draft_dates = {
                "start_date": bundle.get("start_date"),
                "deadline": bundle.get("deadline"),
            }
        except Exception:
            pass

    return APIResponse(
        data={
            "session_id": chat_session.id,
            "pillar_id": chat_session.pillar_id,
            "title": chat_session.title,
            "extracted_context": extracted_ctx,
            "latest_draft": latest_draft,
            "capacity_warning": capacity_warning,
            "draft_dates": draft_dates,
            "messages": [_serialize_message(m) for m in msgs],
        }
    )


@router.delete("/sessions/{session_id}", response_model=APIResponse)
def delete_expert_session(
    session_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    chat_session = session.get(ExpertChatSession, session_id)
    if not chat_session or chat_session.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy phiên tư vấn.")
    session.delete(chat_session)
    session.commit()
    return APIResponse(data={"deleted_session_id": session_id})


@router.post("/chat", response_model=APIResponse)
def send_expert_chat_message(
    payload: ExpertChatTurnRequest,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user),
):
    result = execute_expert_chat_turn(session, current_user, payload)
    return APIResponse(data=result)