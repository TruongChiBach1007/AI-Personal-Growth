"""
Động cơ Chuyên gia AI Cá nhân hóa theo 4 Trụ cột (Pillar Expert Personas):
1. Phân bổ thời gian & cường độ theo Thứ tự ưu tiên Life Audit (Trọng tâm > Phát triển > Duy trì).
2. Sinh Bảng câu hỏi thăm dò tương tác (Discovery Form) sát với mục tiêu cụ thể của người dùng.
3. Tư vấn tự nhiên như Gemini Web/App (kèm phân tích tài liệu NotebookLM nếu có).
4. Thiết kế lộ trình thực tế phân rã từ Mốc lớn (Tháng) ➔ Tuần ➔ Hành động chi tiết từng Ngày (cấm chia cơ học kiểu '0.5 múi' hay '0.07 đơn vị').
"""
import json
import logging
from datetime import date, timedelta
from typing import Any, Optional

from sqlmodel import Session, select

from app.core.config import settings
from app.core.llm import describe_ai_key_mode, get_genai_client
from app.models import (
    ExpertChatMessage,
    ExpertChatSession,
    Goal,
    KnowledgeSource,
    LifeAudit,
    Pillar,
    User,
    utc_now,
)
from app.routers.audit import compute_pillar_time_budgets
from app.schemas import (
    AIPlanDraftSchema,
    CitationItem,
    DailySampleTaskItem,
    DiscoveryQuestionItem,
    ExpertChatTurnRequest,
    ExtractedFactItem,
    GeminiExpertTurnSchema,
    MilestoneInput,
    MonthlyRoadmapItem,
    MonthlyTargetItem,
    WeeklyRoadmapItem,
    WeeklyTargetItem,
)
from app.services.capacity import check_user_capacity
from app.services.knowledge import retrieve_notebook_context

logger = logging.getLogger(__name__)

WEEKDAY_NAMES_VI = {
    0: "Thứ 2",
    1: "Thứ 3",
    2: "Thứ 4",
    3: "Thứ 5",
    4: "Thứ 6",
    5: "Thứ 7",
    6: "Chủ nhật",
}

HEALTH_LABELS_VI = {
    "healthy": "Khỏe mạnh, thể lực tốt",
    "low_activity": "Ít vận động, dễ mệt mỏi",
    "chronic": "Có vấn đề sức khỏe mạn tính cần lưu ý",
    "recovering": "Đang hồi phục thể lực / sau chấn thương",
    "prefer_not_say": "Chưa chia sẻ chi tiết",
}

PRIORITY_LABELS_VI = {
    "focus": "🔥 Trọng tâm ưu tiên #1",
    "develop": "🌱 Phát triển đều",
    "maintain": "🛡️ Duy trì nhẹ nhàng",
}


# ==========================================================
# 1. HỒ SƠ CHUYÊN GIA 4 TRỤ CỘT CỐT LÕI + CUSTOM CATALOG
# ==========================================================
PILLAR_EXPERT_CATALOG: dict[str, dict[str, Any]] = {
    "health": {
        "persona_key": "health",
        "expert_title": "HLV Thể hình, Dinh dưỡng & Giấc ngủ Cá nhân",
        "expert_role_badge": "Pro PT & Holistic Health Coach",
        "icon": "🏋️",
        "accent_bg": "#eefaf5",
        "accent_color": "#14795f",
        "tagline": "Thiết kế lịch tập luyện, dinh dưỡng khoa học và phục hồi sát với thể trạng, thiết bị và quỹ giờ của bạn.",
        "system_instruction": (
            "Bạn là Huấn luyện viên Thể hình Cá nhân chuyên nghiệp (Certified PT - CSCS/NASM) kiêm Chuyên gia Dinh dưỡng & Giấc ngủ. "
            "Bạn luôn giải thích rõ bản chất sinh học thực tế (VD: muốn lộ cơ bụng 6 múi thì bản chất là giảm % mỡ cơ thể bằng thâm hụt Calo nhẹ "
            "+ ăn đủ 1.6-2.0g Protein/kg + tập kháng lực Progressive Overload & bài tập Core, TUYỆT ĐỐI KHÔNG BAO GIỜ chia ngô nghê kiểu 'mỗi tháng đạt 0.5 múi')."
        ),
        "starter_prompts": [
            "Mình muốn giảm mỡ bụng, lên cơ săn chắc (6 múi) trong 3-4 tháng tới",
            "Phân tích giáo án từ tài liệu / link YouTube đính kèm và cá nhân hóa cho mình",
            "Mình ngồi máy tính nhiều, muốn cải thiện thể lực và ngủ sớm trước 23h",
        ],
    },
    "finance": {
        "persona_key": "finance",
        "expert_title": "Cố vấn Chiến lược Sự nghiệp & Tài chính Cá nhân",
        "expert_role_badge": "Senior Career & Personal Finance Strategist",
        "icon": "💼",
        "accent_bg": "#fff7e8",
        "accent_color": "#9a6715",
        "tagline": "Hoạch định lộ trình thăng tiến nghề nghiệp, dự án Portfolio thực chiến và quản trị dòng tiền thông minh.",
        "system_instruction": (
            "Bạn là Cố vấn Chiến lược Sự nghiệp & Tài chính Cá nhân thực chiến. Bạn bóc tách mục tiêu xin việc, thực tập, "
            "thăng tiến hoặc tiết kiệm/đầu tư thành từng giai đoạn kỹ năng, sản phẩm đầu ra (CV, Project, Quỹ tiết kiệm) "
            "và thói quen thực thi hàng ngày rất cụ thể."
        ),
        "starter_prompts": [
            "Mình muốn hoàn thiện Portfolio & ôn phỏng vấn để xin thực tập / việc làm tốt",
            "Giúp mình lập kế hoạch tiết kiệm kỷ luật và quản lý chi tiêu hàng tháng",
            "Cá nhân hóa lộ trình hành động từ tài liệu / khóa học đính kèm",
        ],
    },
    "intellect": {
        "persona_key": "intellect",
        "expert_title": "Chuyên gia Khoa học Học tập & Cố vấn Học thuật",
        "expert_role_badge": "Learning Scientist & Academic Mentor",
        "icon": "📚",
        "accent_bg": "#f0edff",
        "accent_color": "#5b42c8",
        "tagline": "Ứng dụng Active Recall, Spaced Repetition và Feynman để bứt phá Học bổng, GPA, Ngoại ngữ và Kỹ năng sâu.",
        "system_instruction": (
            "Bạn là Chuyên gia Khoa học Học tập & Cố vấn Học thuật đại học. Khi sinh viên/người học đặt mục tiêu (VD: đạt Học bổng KKHT kỳ 2, "
            "đạt IELTS 7.0+, chinh phục môn khó hay đọc sách), bạn hỏi rõ điểm hiện tại, điều kiện xét học bổng trên trường (GPA, điểm rèn luyện, "
            "tín chỉ), các môn trọng tâm và quỹ giờ tự học, sau đó lên chiến lược học từng ngày rõ ràng (học môn gì, bao nhiêu phút, dùng Active Recall, "
            "Spaced Repetition, giải đề ra sao)."
        ),
        "starter_prompts": [
            "Mình muốn đạt Học bổng Khuyến khích Học tập (KKHT) học kỳ tới",
            "Chia nhỏ giáo trình PDF / bài giảng YouTube đính kèm thành lịch học hàng ngày",
            "Mình muốn ôn thi chứng chỉ ngoại ngữ (IELTS / TOEIC) đạt mục tiêu đúng hạn",
        ],
    },
    "family": {
        "persona_key": "family",
        "expert_title": "Chuyên gia Tâm lý Giao tiếp & Cân bằng Cuộc sống",
        "expert_role_badge": "Relationship & Life Balance Coach",
        "icon": "🤝",
        "accent_bg": "#fdf0f5",
        "accent_color": "#a8386b",
        "tagline": "Xây dựng thói quen gắn kết gia đình ấm áp, nâng cao chất lượng giao tiếp và cân bằng cảm xúc.",
        "system_instruction": (
            "Bạn là Chuyên gia Tâm lý Giao tiếp & Cân bằng Cuộc sống. Bạn tinh tế, ấm áp, giúp người dùng biến mong muốn gắn kết "
            "gia đình, người thân và bạn bè thành những hành động cụ thể, tự nhiên và giàu ý nghĩa mỗi ngày/tuần."
        ),
        "starter_prompts": [
            "Mình bận học và làm việc quá, hãy gợi ý lịch gắn kết gia đình ấm áp & khả thi",
            "Mình muốn rèn kỹ năng giao tiếp tự tin, lắng nghe sâu và mở rộng kết nối tốt",
            "Áp dụng bài học từ tài liệu đính kèm thành thói quen ứng xử hàng ngày",
        ],
    },
}


def resolve_pillar_persona(pillar: Optional[Pillar]) -> dict[str, Any]:
    if not pillar:
        return PILLAR_EXPERT_CATALOG["intellect"]

    code = (pillar.code or "").lower().strip()
    name_low = (pillar.name or "").lower()

    if code in PILLAR_EXPERT_CATALOG:
        return PILLAR_EXPERT_CATALOG[code]
    if any(k in name_low or k in code for k in ["sức khỏe", "health", "gym", "thể chất", "thể thao", "fitness"]):
        return PILLAR_EXPERT_CATALOG["health"]
    if any(k in name_low or k in code for k in ["tài chính", "sự nghiệp", "finance", "career", "công việc", "kinh doanh"]):
        return PILLAR_EXPERT_CATALOG["finance"]
    if any(k in name_low or k in code for k in ["gia đình", "quan hệ", "family", "relationship", "kết nối"]):
        return PILLAR_EXPERT_CATALOG["family"]
    if any(k in name_low or k in code for k in ["trí tuệ", "tri thức", "intellect", "học", "đọc sách", "phát triển"]):
        return PILLAR_EXPERT_CATALOG["intellect"]

    return {
        "persona_key": code or "custom",
        "expert_title": f"Chuyên gia Cố vấn {pillar.name}",
        "expert_role_badge": "Dedicated Domain Specialist",
        "icon": "✨",
        "accent_bg": "#f0edff",
        "accent_color": "#5b42c8",
        "tagline": pillar.description or f"Tư vấn chuyên sâu và thiết kế lộ trình cá nhân hóa cho mảng {pillar.name}.",
        "system_instruction": (
            f"Bạn là Chuyên gia Cố vấn thực chiến trong lĩnh vực '{pillar.name}' ({pillar.description}). "
            "Hãy khai thác kỹ điểm xuất phát, điều kiện đạt mục tiêu và quỹ thời gian để thiết kế lộ trình từng ngày rõ ràng."
        ),
        "starter_prompts": [
            f"Tư vấn lộ trình cá nhân hóa chi tiết cho mục tiêu thuộc mảng {pillar.name}",
            "Phân tích tài liệu đính kèm và chuyển thành lịch hành động từng ngày",
        ],
    }


# ==========================================================
# 2. HỒ SƠ CÁ NHÂN HÓA + NGÂN SÁCH THỜI GIAN THEO ƯU TIÊN LIFE AUDIT
# ==========================================================
def build_user_personalization_snapshot(session: Session, user: User, pillar_id: int) -> dict[str, Any]:
    try:
        rest_days_idx = json.loads(user.rest_days_json or "[6]")
    except Exception:
        rest_days_idx = [6]
    rest_days_labels = [WEEKDAY_NAMES_VI.get(i, str(i)) for i in rest_days_idx]

    try:
        interests = json.loads(user.interests_json or "[]")
    except Exception:
        interests = []

    all_pillars = session.exec(
        select(Pillar).where((Pillar.user_id == None) | (Pillar.user_id == user.id))
    ).all()
    all_audits = session.exec(
        select(LifeAudit)
        .where(LifeAudit.user_id == user.id)
        .order_by(LifeAudit.created_at.desc(), LifeAudit.id.desc())
    ).all()
    latest_by_pid: dict[int, LifeAudit] = {}
    for a in all_audits:
        if a.pillar_id not in latest_by_pid:
            latest_by_pid[a.pillar_id] = a

    budgets = compute_pillar_time_budgets(all_pillars, latest_by_pid, user.free_hours_per_day)
    this_budget = next((b for b in budgets if b["pillar_id"] == pillar_id), None)
    focus_pillars = [b["pillar_name"] for b in budgets if b["priority_group"] == "focus" and b["pillar_id"] != pillar_id]

    latest_audit = latest_by_pid.get(pillar_id)
    active_goals = session.exec(
        select(Goal).where(
            Goal.user_id == user.id,
            Goal.pillar_id == pillar_id,
            Goal.level.in_(["year", "sprint"]),
            Goal.status == "active",
        )
    ).all()

    cap = check_user_capacity(
        session=session,
        user=user,
        start_date=date.today(),
        end_date=date.today() + timedelta(days=13),
        additional_daily_minutes=0,
    )

    health_desc = HEALTH_LABELS_VI.get(user.health_status or "", user.health_status or "Chưa cập nhật")
    if user.health_note:
        health_desc = f"{health_desc} ({user.health_note})"

    prio_group = this_budget["priority_group"] if this_budget else (latest_audit.priority_group if latest_audit else "develop")
    rec_daily_min = this_budget["recommended_daily_minutes"] if this_budget else int(user.free_hours_per_day * 60 * 0.35)
    share_pct = this_budget["share_percent"] if this_budget else 25.0

    return {
        "full_name": user.full_name,
        "occupation": user.occupation or "Chưa khai báo",
        "main_goal": user.main_goal or "Chưa khai báo",
        "interests": interests,
        "health_summary": health_desc,
        "free_hours_per_day": user.free_hours_per_day,
        "daily_limit_minutes": int(user.free_hours_per_day * 60),
        "rest_days_labels": rest_days_labels,
        "audit_score": latest_audit.score if latest_audit else None,
        "audit_current_state": latest_audit.current_state if latest_audit else "",
        "audit_gap": latest_audit.gap if latest_audit else "",
        "audit_priority": prio_group,
        "audit_priority_label": PRIORITY_LABELS_VI.get(prio_group, "🌱 Phát triển đều"),
        "recommended_pillar_daily_minutes": rec_daily_min,
        "pillar_share_percent": share_pct,
        "other_focus_pillars": focus_pillars,
        "all_pillar_budgets": budgets,
        "active_goals_titles": [g.title for g in active_goals[:5]],
        "currently_overloaded_days": cap.get("overloaded_days_count", 0),
        "ai_key_mode": describe_ai_key_mode(),
    }


def build_welcome_message(pillar: Pillar, persona: dict[str, Any], snapshot: dict[str, Any], source_count: int) -> str:
    first_name = (snapshot["full_name"] or "bạn").strip().split()[-1]
    rest_str = ", ".join(snapshot["rest_days_labels"]) if snapshot["rest_days_labels"] else "không cố định"

    prio_note = (
        f"Theo kết quả **Life Audit**, bạn đang xếp **{pillar.name}** ở mức **{snapshot['audit_priority_label']}** "
        f"(ngân sách thời gian tối ưu khoảng **~{snapshot['recommended_pillar_daily_minutes']} phút/ngày**, "
        f"chiếm {snapshot['pillar_share_percent']}% quỹ rảnh {snapshot['free_hours_per_day']}h/ngày, nghỉ {rest_str})."
    )
    if snapshot["other_focus_pillars"] and snapshot["audit_priority"] != "focus":
        prio_note += (
            f" Vì bạn đang ưu tiên trọng tâm hơn cho **{', '.join(snapshot['other_focus_pillars'])}**, "
            f"mình sẽ thiết kế kế hoạch ở mảng này thật tinh gọn và hiệu quả để bạn không bị quá tải."
        )

    source_note = (
        f"\n\n📎 Bạn đang bật **{source_count} nguồn tài liệu tham khảo** — mình sẽ phân tích sát nội dung đó để cá nhân hóa cho bạn."
        if source_count > 0
        else "\n\n💡 Bạn có thể đính kèm **link YouTube, PDF, DOCX** ở thanh công cụ nếu muốn học/tập theo tài liệu riêng, hoặc nhắn thẳng mục tiêu bên dưới để mình tư vấn chuyên sâu từ đầu!"
    )

    return (
        f"Chào **{first_name}**! Mình là **{persona['expert_title']}** {persona['icon']}.\n\n"
        f"{prio_note}"
        f"{source_note}\n\n"
        f"**Bạn muốn đạt mục tiêu cụ thể gì ở trụ cột {pillar.name}?** Hãy nhập bên dưới, mình sẽ hiển thị ngay **bảng câu hỏi thăm dò nhanh** để thiết kế lộ trình chi tiết từng ngày cho riêng bạn!"
    )


# ==========================================================
# 3. BỘ PHÂN TÍCH MỤC TIÊU THỰC TẾ DỰ PHÒNG (CHỐNG CHIA CƠ HỌC '0.5 MÚI' / '0.07 ĐƠN VỊ')
# ==========================================================
def _build_domain_discovery_questions(goal_text: str, persona_key: str, rec_min: int) -> list[DiscoveryQuestionItem]:
    g = goal_text.lower()

    if any(k in g for k in ["học bổng", "hbong", "kkht", "gpa", "điểm", "học kỳ", "kì ", "kỳ ", "môn", "thi "]):
        return [
            DiscoveryQuestionItem(
                question_id="current_gpa",
                question="1. Điểm trung bình (GPA) hiện tại của bạn và điều kiện đạt học bổng KKHT trên trường/khoa là bao nhiêu?",
                placeholder="VD: GPA hiện tại 3.25/4.0; trường yêu cầu GPA >= 3.60 và Điểm rèn luyện >= 85",
                suggested_options=[
                    "GPA ~3.2, trường cần GPA ≥ 3.6 & ĐRL ≥ 85",
                    "GPA ~3.4, cạnh tranh top 10% khoa (cần ≥ 3.75)",
                    "Đang năm nhất/mới bắt đầu kỳ, nhắm GPA ≥ 3.6",
                ],
            ),
            DiscoveryQuestionItem(
                question_id="key_subjects",
                question="2. Học kỳ này bạn học mấy môn, trong đó những môn nào nhiều tín chỉ (3-4 tín) hoặc khó lấy điểm A nhất?",
                placeholder="VD: 5 môn (16 tín), nặng nhất là Giải tích 2, Cấu trúc dữ liệu & Mạng máy tính",
                suggested_options=[
                    "4-5 môn chuyên ngành nhiều bài tập lớn / code",
                    "5-6 môn nặng lý thuyết & thi tự luận cuối kỳ",
                    "Kết hợp cả môn đại cương toán/lý và môn chuyên ngành",
                ],
            ),
            DiscoveryQuestionItem(
                question_id="study_schedule",
                question=f"3. Ngoài giờ trên lớp, bạn có thể dành khung giờ nào để tự học sâu (gợi ý theo độ ưu tiên của bạn: ~{rec_min} phút/ngày)?",
                placeholder="VD: Buổi tối 20h00 - 21h30 các ngày trong tuần, cuối tuần ôn tổng hợp",
                suggested_options=[
                    f"Khoảng {rec_min} phút mỗi tối (20h - 21h30)",
                    "90-120 phút/ngày chia làm 2 ca (sáng sớm & tối)",
                    "Tập trung mạnh 5 ngày trong tuần, cuối tuần làm bài tập nhóm",
                ],
            ),
            DiscoveryQuestionItem(
                question_id="study_pain_point",
                question="4. Khó khăn lớn nhất hiện tại của bạn khi ôn học phần trên trường là gì?",
                placeholder="VD: Hay dồn đến sát thi mới học, dễ xao nhãng điện thoại, thiếu tài liệu đề cũ...",
                suggested_options=[
                    "Hay để dồn kiến thức sát kỳ thi giữa kỳ / cuối kỳ",
                    "Đọc lý thuyết nhanh quên, vào phòng thi thiếu tốc độ giải đề",
                    "Điểm quá trình tốt nhưng thi cuối kỳ hay mất điểm câu khó",
                ],
            ),
        ]

    if any(k in g for k in ["6 múi", "sáu múi", "cơ bụng", "giảm mỡ", "giảm cân", "tăng cơ", "gym", "thể hình", "body"]):
        return [
            DiscoveryQuestionItem(
                question_id="body_stats",
                question="1. Chiều cao, cân nặng (hoặc ước lượng % mỡ bụng hiện tại) của bạn đang ở mức nào?",
                placeholder="VD: Cao 1m72, nặng 70kg, hơi tích mỡ bụng dưới do ngồi nhiều",
                suggested_options=[
                    "Người cân đối nhưng còn lớp mỡ bụng che cơ (Skinny-fat / ~18-22% mỡ)",
                    "Đang thừa khoảng 4-8kg mỡ, muốn giảm mỡ toàn thân & săn chắc",
                    "Người gầy, muốn tăng cơ nạc kết hợp tập rõ cơ bụng",
                ],
            ),
            DiscoveryQuestionItem(
                question_id="workout_env",
                question="2. Bạn có điều kiện tập luyện ở đâu và kinh nghiệm tập hiện tại ra sao?",
                placeholder="VD: Phòng Gym gần nhà đủ máy, đã biết các bài cơ bản / hoặc tập tại nhà có tạ đơn",
                suggested_options=[
                    "Phòng Gym đầy đủ máy & tạ (mới tập / tập lại)",
                    "Phòng Gym (đã tập > 6 tháng, muốn tối ưu lịch siết cơ)",
                    "Tập tại nhà (Bodyweight / xà đơn / tạ đơn)",
                ],
            ),
            DiscoveryQuestionItem(
                question_id="workout_schedule",
                question=f"3. Bạn có thể duy trì mấy buổi tập/tuần và mỗi buổi khoảng bao lâu (ngân sách gợi ý: ~{rec_min} phút)?",
                placeholder="VD: 4 buổi/tuần (Thứ 2, 3, 5, 6), mỗi buổi 50-60 phút chiều tối",
                suggested_options=[
                    "4 buổi/tuần · 45-60 phút/buổi (Lịch Upper/Lower tối ưu)",
                    "3 buổi/tuần · 60 phút/buổi (Lịch Fullbody tiết kiệm thời gian)",
                    "5 buổi/tuần · 45-60 phút/buổi + đi bộ hàng ngày",
                ],
            ),
            DiscoveryQuestionItem(
                question_id="nutrition_habit",
                question="4. Chế độ ăn uống & sinh hoạt hiện tại của bạn như thế nào?",
                placeholder="VD: Tự nấu ăn được 2 bữa, hay ăn cơm ngoài buổi trưa, đôi khi thức quá 23h30",
                suggested_options=[
                    "Tự chủ được bữa ăn, sẵn sàng ăn giàu đạm & cắt đồ ngọt",
                    "Ăn cơm quán/căng-tin là chính, cần mẹo ước lượng Calo đơn giản",
                    "Hay đói đêm / uống trà sữa, cần lộ trình điều chỉnh từ từ",
                ],
            ),
        ]

    # Bộ câu hỏi thăm dò thích ứng thông minh cho mọi mục tiêu khác theo Trụ cột
    return [
        DiscoveryQuestionItem(
            question_id="current_baseline",
            question="1. Điểm xuất phát hiện tại của bạn đối với mục tiêu này đang ở mức nào?",
            placeholder="Mô tả ngắn trình độ, con số hiện tại hoặc những gì bạn đã chuẩn bị...",
            suggested_options=[
                "Mới bắt đầu từ con số 0, cần lộ trình bài bản từ nền tảng",
                "Đã có nền tảng cơ bản nhưng làm chưa đều, hay bị ngắt quãng",
                "Đã có kinh nghiệm, muốn tăng tốc đạt chuẩn kết quả cao",
            ],
        ),
        DiscoveryQuestionItem(
            question_id="success_criteria",
            question="2. Tiêu chí/điều kiện cụ thể nào giúp bạn biết chắc mình đã đạt thành công mục tiêu này?",
            placeholder="VD: Đạt chứng chỉ IELTS 7.0, hoàn thành sản phẩm chạy thật, tiết kiệm đủ 20 triệu...",
            suggested_options=[
                "Đạt điểm số / chứng chỉ / cột mốc định lượng rõ ràng",
                "Hoàn thành dự án / sản phẩm thực tế có thể nghiệm thu",
                "Hình thành thói quen kỷ luật tự giác đều đặn mỗi tuần",
            ],
        ),
        DiscoveryQuestionItem(
            question_id="daily_commitment",
            question=f"3. Bạn muốn dành mấy buổi/tuần và khung giờ nào cho mục tiêu này (AI gợi ý ~{rec_min} phút/ngày theo ưu tiên Life Audit)?",
            placeholder="VD: 5 buổi/tuần vào khung 20h00 - 21h00 tối...",
            suggested_options=[
                f"5 buổi/tuần · khoảng {rec_min} phút mỗi buổi",
                f"4 buổi/tuần · tập trung sâu {max(30, rec_min)} phút/buổi",
                "Mỗi ngày một phiên ngắn 25-35 phút đều đặn",
            ],
        ),
    ]


def _build_realistic_fallback_plan(
    goal_title_raw: str,
    combined_answers: str,
    persona_key: str,
    rec_daily_min: int,
    is_focus_pillar: bool,
    is_hard_habit_req: bool,
    active_sources: list[KnowledgeSource],
) -> tuple[str, AIPlanDraftSchema]:
    """Sinh kế hoạch thực tế, giàu tính chuyên môn khi không có kết nối Gemini trực tuyến."""
    g_low = f"{goal_title_raw} {combined_answers}".lower()
    session_min = max(25, min(90, rec_daily_min))
    hard_flag = bool(is_hard_habit_req or is_focus_pillar)
    src_note = (
        f"Kết hợp nguyên lý rút ra từ tài liệu đính kèm (*{active_sources[0].title[:55]}*)."
        if active_sources
        else "Áp dụng phương pháp khoa học chuẩn chuyên gia trong lĩnh vực."
    )

    # TRƯỜNG HỢP 1: HỌC BỔNG / GPA / THI CỬ
    if any(k in g_low for k in ["học bổng", "hbong", "kkht", "gpa", "học kỳ", "kì ", "kỳ ", "môn"]):
        clean_title = "Chinh phục Học bổng Khuyến khích Học tập (KKHT) Học kỳ 2"
        strategy = (
            f"Để đạt Học bổng KKHT bền vững mà không học vẹt sát ngày thi, chiến lược chia làm **3 trụ cột hành động mỗi tuần** "
            f"(tổng ~{session_min} phút/ngày): **(1) Active Recall ngay trong tuần** cho các môn 3–4 tín chỉ (đóng giáo trình tự tóm tắt lại ý cốt lõi sau mỗi buổi lên lớp), "
            f"**(2) Luyện bài tập phân loại & làm chủ điểm quá trình/giữa kỳ đạt chuẩn A (≥ 8.5)**, và "
            f"**(3) Spaced Repetition (ôn ngắt quãng chu kỳ 3–7–14 ngày)** kết hợp tích lũy đủ Điểm rèn luyện ngoại khóa."
        )
        m_roadmap = [
            MonthlyRoadmapItem(
                month_index=1,
                title="Tháng 1: Lập bản đồ học phần, nắm chắc nền tảng chương đầu & săn điểm chuyên cần/quá trình",
                focus_summary="Xác định trọng số điểm từng môn, tạo bộ câu hỏi Active Recall ngay từ tuần đầu, không để tồn đọng lý thuyết.",
                target_metric="Hoàn thành 100% tóm tắt & bài tập các chương đầu của nhóm môn nhiều tín chỉ",
            ),
            MonthlyRoadmapItem(
                month_index=2,
                title="Tháng 2: Bứt phá điểm Giữa kỳ đạt A & triển khai sớm Bài tập lớn / Đồ án môn học",
                focus_summary="Giải đề giữa kỳ các khóa trước, trao đổi giảng viên chốt đề tài Bài tập lớn chất lượng cao, tích lũy minh chứng Điểm rèn luyện.",
                target_metric="Điểm kiểm tra giữa kỳ trung bình ≥ 8.5/10 & xong 70% Bài tập lớn",
            ),
            MonthlyRoadmapItem(
                month_index=3,
                title="Tháng 3: Tổng ôn Spaced Repetition, bấm giờ luyện đề cuối kỳ & tối ưu hóa GPA mục tiêu",
                focus_summary="Luyện đề thi thật dưới áp lực thời gian, rà soát sổ tay lỗi sai để không mất điểm câu dễ và ăn trọn câu phân loại.",
                target_metric="Giải trọn bộ 5 đề thi mẫu/môn với độ chính xác ≥ 90% & đủ điểm rèn luyện loại Xuất sắc/Tốt",
            ),
        ]
        w_roadmap = [
            WeeklyRoadmapItem(week_index=1, month_index=1, title="Tuần 1: Phân tích đề cương các môn kỳ 2, trọng số tín chỉ & thiết lập lịch tự học", focus_actions="Lập bảng mục tiêu điểm từng môn để đạt chuẩn GPA học bổng; tóm tắt bài giảng tuần 1."),
            WeeklyRoadmapItem(week_index=2, month_index=1, title="Tuần 2: Áp dụng Active Recall cho nhóm môn 3-4 tín chỉ & giải hết bài tập chương 1-2", focus_actions="Tự đặt câu hỏi kiểm tra sau giờ học; lập sổ tay công thức/khái niệm dễ nhầm."),
            WeeklyRoadmapItem(week_index=3, month_index=1, title="Tuần 3: Ôn lặp lại ngắt quãng (Spaced Repetition) cụm kiến thức đầu kỳ & săn đề cương khóa trước", focus_actions="Ôn lại bộ Flashcard tuần 1-2; xin kinh nghiệm & bộ đề từ anh chị khóa trên."),
            WeeklyRoadmapItem(week_index=4, month_index=1, title="Tuần 4: Tổng kiểm tra kiến thức Tháng 1 & đăng ký hoạt động cộng Điểm rèn luyện", focus_actions="Tự làm mini-test 45 phút cho từng môn nặng; chốt nhóm làm Bài tập lớn."),
            WeeklyRoadmapItem(week_index=5, month_index=2, title="Tuần 5: Tăng tốc luyện dạng bài nâng cao chuẩn bị thi Giữa kỳ", focus_actions="Giải trọn các dạng bài tập trọng tâm thường ra thi giữa kỳ."),
            WeeklyRoadmapItem(week_index=6, month_index=2, title="Tuần 6: Bấm giờ giải đề thi thử Giữa kỳ & lấp lỗ hổng kiến thức", focus_actions="Chữa kỹ từng lỗi sai vào sổ tay Error Log; hỏi giảng viên/trợ giảng phần chưa rõ."),
        ]
        d_tasks = [
            DailySampleTaskItem(
                day_offset=0,
                title="Học sâu môn nhiều tín chỉ: Tự hệ thống lại bài giảng không nhìn tài liệu",
                method_guide="Active Recall + Kỹ thuật Feynman (2 Pomodoro)",
                estimated_minutes=max(30, int(session_min * 0.65)),
                is_hard_habit=hard_flag,
            ),
            DailySampleTaskItem(
                day_offset=1,
                title="Giải 4-6 bài tập tự luận / thực hành chuyên sâu & ghi chú bẫy thường gặp",
                method_guide="Deliberate Practice + Sổ tay lỗi sai (Error Log)",
                estimated_minutes=max(30, int(session_min * 0.65)),
                is_hard_habit=hard_flag,
            ),
            DailySampleTaskItem(
                day_offset=2,
                title="Ôn ngắt quãng Flashcard & câu hỏi trọng tâm các chương đã học trong tuần",
                method_guide="Spaced Repetition 15-25 phút cuối buổi",
                estimated_minutes=max(20, int(session_min * 0.35)),
                is_hard_habit=False,
            ),
        ]
        freq = 5
        unit = "buổi học sâu"
        target_val = 60.0

    # TRƯỜNG HỢP 2: 6 MÚI / GIẢM MỠ / TĂNG CƠ / GYM
    elif any(k in g_low for k in ["6 múi", "sáu múi", "cơ bụng", "giảm mỡ", "giảm cân", "tăng cơ", "gym", "thể hình"]):
        clean_title = "Giảm mỡ toàn thân & Điêu khắc cơ bụng săn chắc (Body Recomposition)"
        strategy = (
            f"Cơ bụng 6 múi lộ rõ nhờ **2 yếu tố khoa học song hành** (chứ không phải chia đều '0.5 múi/tháng'): "
            f"**(1) Giảm tỷ lệ mỡ cơ thể (Body Fat)** thông qua mức thâm hụt nhẹ **300–400 kcal/ngày** + ăn đủ **1.6–2.0g Protein/kg cân nặng** để giữ cơ, "
            f"kết hợp **(2) Tập kháng lực đa khớp (Compound) + 2–3 bài gập bụng có kháng lực (Weighted Core)** khoảng **{session_min} phút/buổi** "
            f"để múi cơ bụng dày và rõ nét khi lớp mỡ mỏng dần."
        )
        m_roadmap = [
            MonthlyRoadmapItem(
                month_index=1,
                title="Tháng 1: Chuẩn hóa kỹ thuật Compound, kích hoạt cơ Core & thiết lập thâm hụt Calo bền vững",
                focus_summary="Làm quen lịch tập 4 buổi/tuần, cắt đồ uống có đường, đảm bảo đủ đạm mỗi bữa và đi bộ 7.000-8.000 bước/ngày.",
                target_metric="Giảm ~1.2 - 1.8kg mỡ thừa, vòng eo giảm 2-3cm, nắm chuẩn form bài tập",
            ),
            MonthlyRoadmapItem(
                month_index=2,
                title="Tháng 2: Tăng tải Progressive Overload & bổ sung Cardio Zone 2 đốt mỡ sâu",
                focus_summary="Tăng dần mức tạ/số lần lặp ở các bài chính và bài bụng (Cable Crunch / Hanging Leg Raise), giữ giấc ngủ đủ 7-8 tiếng.",
                target_metric="Cơ thân trên rõ nét hơn, giảm thêm ~1.5 - 2kg mỡ, đường cơ bụng trên bắt đầu hiện rõ",
            ),
            MonthlyRoadmapItem(
                month_index=3,
                title="Tháng 3: Tinh chỉnh siết nét cơ bụng dưới & duy trì vóc dáng ổn định không tích mỡ lại",
                focus_summary="Tối ưu lượng tinh bột quanh buổi tập để cơ căng nét, kiểm soát stress tránh tích nước vùng bụng.",
                target_metric="Đạt ngưỡng % mỡ mục tiêu, cơ bụng săn chắc & duy trì thói quen lâu dài",
            ),
        ]
        w_roadmap = [
            WeeklyRoadmapItem(week_index=1, month_index=1, title="Tuần 1: Đo chỉ số cơ thể (cân nặng, vòng eo), chuẩn hóa lịch tập & cắt calo rỗng", focus_actions="Chụp ảnh/đo vòng eo ngày đầu; thực hiện đủ các buổi tập kháng lực vừa sức (RPE 7)."),
            WeeklyRoadmapItem(week_index=2, month_index=1, title="Tuần 2: Ổn định mức đạm (Protein) hàng ngày & tập chuyên sâu nhóm cơ Core có kiểm soát", focus_actions="Bổ sung 15 phút tập Core cuối buổi (Plank, Leg Raise, Crunch chậm 3 giây hạ tạ)."),
            WeeklyRoadmapItem(week_index=3, month_index=1, title="Tuần 3: Áp dụng Progressive Overload tăng nhẹ mức tạ/số rep & duy trì 8.000 bước chân/ngày", focus_actions="Ghi chép mức tạ từng buổi; thêm 15-20 phút đi bộ dốc sau tập tạ."),
            WeeklyRoadmapItem(week_index=4, month_index=1, title="Tuần 4: Đánh giá tiến độ vòng eo cuối Tháng 1 & điều chỉnh nhẹ khẩu phần Calo", focus_actions="Đo lại cân nặng trung bình tuần và vòng eo sáng sớm để tinh chỉnh thực đơn Tháng 2."),
        ]
        d_tasks = [
            DailySampleTaskItem(
                day_offset=0,
                title="Buổi tập Kháng lực trọng tâm + 3 bài cơ bụng có kiểm soát (Crunch / Leg Raise / Plank)",
                method_guide="Progressive Overload · Nghỉ 60-90s giữa hiệp",
                estimated_minutes=session_min,
                is_hard_habit=hard_flag,
            ),
            DailySampleTaskItem(
                day_offset=1,
                title="Đi bộ nhanh / Cardio Zone 2 hỗ trợ đốt mỡ & kiểm soát bữa ăn giàu Protein",
                method_guide="Nhịp tim 125-135 bpm · Thâm hụt ~350 kcal/ngày",
                estimated_minutes=max(20, min(35, session_min)),
                is_hard_habit=False,
            ),
        ]
        freq = 4
        unit = "buổi tập chuẩn"
        target_val = 48.0

    # TRƯỜNG HỢP 3: CÁC MỤC TIÊU CHUNG KHÁC (NGOẠI NGỮ, DỰ ÁN, TÀI CHÍNH, GIA ĐÌNH...)
    else:
        clean_title = goal_title_raw.strip()[:120]
        strategy = (
            f"Lộ trình được thiết kế theo nguyên tắc **Chia nhỏ từ Đích lớn xuống Hành động ngày** với ngân sách "
            f"**~{session_min} phút/ngày** (phù hợp với thứ tự ưu tiên Life Audit của bạn). {src_note}"
        )
        m_roadmap = [
            MonthlyRoadmapItem(
                month_index=1,
                title=f"Tháng 1: Xây dựng nền tảng vững chắc & nhịp kỷ luật cho '{clean_title[:55]}'",
                focus_summary="Thiết lập môi trường, hoàn thành các bước khởi động cốt lõi mà không gây quá tải.",
                target_metric="Duy trì tỷ lệ hoàn thành ≥ 85% các phiên thực hành trong tháng đầu",
            ),
            MonthlyRoadmapItem(
                month_index=2,
                title="Tháng 2: Tăng tốc thực hành chuyên sâu & tạo kết quả kiểm chứng thực tế",
                focus_summary="Nâng độ khó bài tập/công việc và đo lường đầu ra cụ thể mỗi cuối tuần.",
                target_metric="Hoàn thành cột mốc trọng tâm giữa kỳ với sản phẩm/chỉ số rõ ràng",
            ),
            MonthlyRoadmapItem(
                month_index=3,
                title="Tháng 3: Hoàn thiện mục tiêu đầu ra, tổng kết & chuyển thành thói quen bền vững",
                focus_summary="Tối ưu các điểm còn yếu và nghiệm thu kết quả cuối lộ trình.",
                target_metric="Đạt 100% tiêu chí hoàn thành mục tiêu đã đề ra",
            ),
        ]
        w_roadmap = [
            WeeklyRoadmapItem(week_index=1, month_index=1, title="Tuần 1: Chuẩn bị tài liệu/công cụ & hoàn thành chặng khởi động đầu tiên", focus_actions="Thiết lập khung giờ cố định và thực hiện 4 phiên đầu tiên."),
            WeeklyRoadmapItem(week_index=2, month_index=1, title="Tuần 2: Đi sâu vào kỹ năng/hạng mục cốt lõi & ghi chép tiến bộ", focus_actions="Thực hành tập trung không xao nhãng, tự rà soát kết quả cuối tuần."),
            WeeklyRoadmapItem(week_index=3, month_index=1, title="Tuần 3: Nâng dần chất lượng thực thi & tháo gỡ điểm nghẽn", focus_actions="Tập trung khắc phục phần khó nhất đã phát hiện ở 2 tuần đầu."),
            WeeklyRoadmapItem(week_index=4, month_index=1, title="Tuần 4: Đánh giá cột mốc Tháng 1 & tinh chỉnh nhịp độ cho Tháng 2", focus_actions="Kiểm tra kết quả thực tế đạt được so với kỳ vọng ban đầu."),
        ]
        d_tasks = [
            DailySampleTaskItem(
                day_offset=0,
                title=f"Phiên thực hành tập trung sâu (Deep Work): {clean_title[:65]}",
                method_guide="Tắt thông báo · Tập trung 100% vào đầu ra cụ thể",
                estimated_minutes=session_min,
                is_hard_habit=hard_flag,
            ),
            DailySampleTaskItem(
                day_offset=1,
                title="Rà soát kết quả vừa làm, ghi chú điểm cải thiện & chuẩn bị bước kế tiếp",
                method_guide="Active Reflection 15-20 phút",
                estimated_minutes=20,
                is_hard_habit=False,
            ),
        ]
        freq = 4 if session_min >= 35 else 3
        unit = "phiên hoàn thành"
        target_val = float(freq * 12)

    draft = AIPlanDraftSchema(
        goal_type="habit" if persona_key in {"health", "family"} else "measurable",
        suggested_title=clean_title,
        strategy_overview=strategy,
        target_value=target_val,
        unit=unit,
        frequency_per_week=freq,
        is_hard_habit=hard_flag,
        daily_throughput_limit=None,
        needs_clarification=False,
        clarifying_questions=[],
        assumptions=[
            f"Cân đối theo độ ưu tiên Life Audit (~{session_min} phút/ngày, {freq} buổi/tuần).",
            src_note,
        ],
        uncertainties=["Có thể tinh chỉnh linh hoạt tiêu đề Tháng, Tuần và từng việc Ngày ngay bên dưới trước khi lưu."],
        milestones=[
            MilestoneInput(title=m.title, order_index=m.month_index, estimated_hours=round(freq * 4 * (session_min / 60), 1), deadline_offset_days=m.month_index * 30)
            for m in m_roadmap
        ],
        monthly_targets=[MonthlyTargetItem(month=m.month_index, target=float(freq * 4), unit=unit) for m in m_roadmap],
        weekly_targets=[WeeklyTargetItem(week=w.week_index, target=float(freq), unit=unit) for w in w_roadmap[:4]],
        monthly_roadmap=m_roadmap,
        weekly_roadmap=w_roadmap,
        daily_sample_tasks=d_tasks,
    )
    return strategy, draft


def _build_fallback_expert_turn(
    req: ExpertChatTurnRequest,
    user: User,
    pillar: Pillar,
    persona: dict[str, Any],
    snapshot: dict[str, Any],
    prior_user_messages: list[str],
    extracted_ctx: dict[str, str],
    active_sources: list[KnowledgeSource],
    candidate_citations: list[dict[str, str]],
) -> tuple[GeminiExpertTurnSchema, str]:
    turn_count = len(prior_user_messages) + 1
    first_goal = extracted_ctx.get("Mục tiêu đặt ra") or (prior_user_messages[0] if prior_user_messages else req.message)
    combined_answers = " | ".join((prior_user_messages + [req.message])[-5:])

    new_facts: list[ExtractedFactItem] = []
    if turn_count == 1:
        new_facts.append(ExtractedFactItem(key="Mục tiêu đặt ra", value=req.message.strip()[:200]))
    else:
        new_facts.append(ExtractedFactItem(key=f"Thông tin thăm dò #{turn_count - 1}", value=req.message.strip()[:300]))

    citations = [
        CitationItem(source_title=c["source_title"], locator=c["locator"], snippet=c["snippet"])
        for c in candidate_citations[:3]
    ]

    rec_min = int(snapshot.get("recommended_pillar_daily_minutes") or 45)
    is_focus = snapshot.get("audit_priority") == "focus"

    # Lượt 1 (nếu chưa bấm force_generate_plan): Hiện Bảng câu hỏi thăm dò sát mục tiêu!
    if not req.force_generate_plan and turn_count == 1 and len(req.message.split()) < 45:
        q_form = _build_domain_discovery_questions(req.message, persona["persona_key"], rec_min)
        source_intro = (
            f"\n\n📖 Mình cũng đã quét qua nội dung tài liệu **{active_sources[0].title}** bạn đính kèm để chuẩn bị kết hợp vào lộ trình."
            if active_sources
            else ""
        )
        reply_md = (
            f"Mục tiêu rất hay và rõ hướng! Với góc nhìn của **{persona['expert_title']}**, để kế hoạch đưa ra **thực sự sát thực tế** "
            f"(tránh lý thuyết chung chung và khớp đúng ngân sách **~{rec_min} phút/ngày** theo thứ tự ưu tiên Life Audit của bạn), "
            f"mình cần nắm nhanh vài thông tin nền tảng của riêng bạn.{source_intro}\n\n"
            f"👇 **Bạn điền hoặc bấm chọn nhanh vào Bảng thông tin thăm dò ngay bên dưới nhé!** "
            f"Ngay sau đó mình sẽ lên bản đề xuất chi tiết (mỗi ngày làm gì, bao lâu, phương pháp nào) để bạn xem và chỉnh sửa thoải mái trước khi lưu."
        )
        return (
            GeminiExpertTurnSchema(
                expert_reply_markdown=reply_md,
                discovery_stage="discovering",
                readiness_score=45,
                discovery_form=q_form,
                follow_up_questions=[q.question for q in q_form[:3]],
                quick_replies=[],
                extracted_facts=new_facts,
                citations=citations,
                proposed_plan=None,
            ),
            "python_expert_fallback",
        )

    # Từ lượt 2 trở đi (sau khi điền bảng thăm dò) hoặc bấm Tổng hợp kế hoạch -> Sinh bản đề xuất chi tiết chưa lưu!
    strategy_md, plan_draft = _build_realistic_fallback_plan(
        goal_title_raw=first_goal,
        combined_answers=combined_answers,
        persona_key=persona["persona_key"],
        rec_daily_min=rec_min,
        is_focus_pillar=is_focus,
        is_hard_habit_req=req.is_hard_habit,
        active_sources=active_sources,
    )

    daily_lines = "\n".join(
        f"- **{t.title}** *(~{t.estimated_minutes} phút — Phương pháp: {t.method_guide})*"
        for t in plan_draft.daily_sample_tasks
    )
    month_lines = "\n".join(
        f"- **{m.title}** → *{m.target_metric}*"
        for m in plan_draft.monthly_roadmap
    )

    reply_md = (
        f"### 🎯 Đề xuất Chiến lược Cá nhân hóa dành riêng cho bạn *(Chưa lưu — bạn xem & tinh chỉnh thoải mái)*\n\n"
        f"{strategy_md}\n\n"
        f"#### 🗓️ Lộ trình chia nhỏ từ Mốc lớn xuống từng giai đoạn:\n"
        f"{month_lines}\n\n"
        f"#### ☀️ Nhịp hành động mẫu trong một ngày của bạn:\n"
        f"{daily_lines}\n\n"
        f"---\n"
        f"💬 **Bạn thấy khối lượng và phương pháp này đã vừa sức chưa?** Bạn có thể nhắn tiếp ở dưới để mình điều chỉnh "
        f"(VD: *\"đổi sang học buổi sáng\"*, *\"thêm bài tập môn X\"*), hoặc sửa trực tiếp các dòng Tháng / Tuần / Việc hàng ngày "
        f"ở **Bảng Đề Xuất Kế Hoạch** bên dưới rồi bấm **Xác nhận & Lưu** nhé!"
    )

    return (
        GeminiExpertTurnSchema(
            expert_reply_markdown=reply_md,
            discovery_stage="plan_generated",
            readiness_score=95,
            discovery_form=[],
            follow_up_questions=[],
            quick_replies=[
                "Giảm nhẹ thời lượng mỗi ngày xuống khoảng 20% cho đỡ áp lực",
                "Chi tiết hóa thêm phương pháp thực hành cho tuần đầu tiên",
                "Thêm 1 đầu việc ôn tập / kiểm tra ngắn vào cuối tuần",
            ],
            extracted_facts=new_facts,
            citations=citations,
            proposed_plan=plan_draft,
        ),
        "python_expert_fallback",
    )


# ==========================================================
# 4. ĐỘNG CƠ GEMINI / VERTEX AI EXPRESS CHÍNH THỨC
# ==========================================================
def execute_expert_chat_turn(
    session: Session,
    user: User,
    req: ExpertChatTurnRequest,
) -> dict[str, Any]:
    pillar = session.get(Pillar, req.pillar_id)
    if not pillar:
        pillar = Pillar(id=req.pillar_id, code="intellect", name="Trụ cột cá nhân", description="Phát triển cá nhân")

    persona = resolve_pillar_persona(pillar)
    snapshot = build_user_personalization_snapshot(session, user, req.pillar_id)

    chat_session: Optional[ExpertChatSession] = None
    if req.session_id:
        chat_session = session.get(ExpertChatSession, req.session_id)
        if chat_session and chat_session.user_id != user.id:
            chat_session = None

    if not chat_session:
        chat_session = ExpertChatSession(
            user_id=user.id,
            pillar_id=req.pillar_id,
            title=req.message.strip()[:80] or f"Tư vấn {pillar.name}",
            extracted_context_json="{}",
        )
        session.add(chat_session)
        session.flush()

    prior_msgs = session.exec(
        select(ExpertChatMessage)
        .where(ExpertChatMessage.session_id == chat_session.id)
        .order_by(ExpertChatMessage.created_at.asc(), ExpertChatMessage.id.asc())
    ).all()
    prior_user_messages = [m.content for m in prior_msgs if m.role == "user"]

    try:
        extracted_ctx: dict[str, str] = json.loads(chat_session.extracted_context_json or "{}")
    except Exception:
        extracted_ctx = {}

    is_free_chat = (
        extracted_ctx.get("chat_mode") == "free"
        or (chat_session.title or "").strip().lower() == "chat tự do"
        or (chat_session.title or "").strip().startswith("💬")
    )
    if is_free_chat:
        extracted_ctx["chat_mode"] = "free"
        persona = {
            "persona_key": "general",
            "expert_title": "Trợ lý AI Đa năng",
            "expert_role_badge": "General AI Assistant",
            "icon": "✨",
            "accent_bg": "#151932",
            "accent_color": "#8b5cf6",
            "tagline": "Trò chuyện tự do, giải đáp mọi chủ đề và hỗ trợ lập kế hoạch khi cần.",
            "system_instruction": (
                "Bạn là Trợ lý AI cá nhân thông minh, đa năng và thân thiện. "
                "Bạn trả lời trực tiếp, tự nhiên và chính xác mọi câu hỏi của người dùng trên bất kỳ lĩnh vực nào "
                "(học tập, lập trình, sức khỏe, kỹ năng, đời sống, sáng tạo, tài chính...). "
                "TUYỆT ĐỐI KHÔNG tự ý gán ghép hoặc lái cuộc trò chuyện sang chủ đề Tài chính hay bất kỳ trụ cột cố định nào trừ khi người dùng chủ động hỏi về chủ đề đó."
            ),
            "starter_prompts": [],
        }

    user_msg = ExpertChatMessage(
        session_id=chat_session.id,
        role="user",
        content=req.message.strip(),
    )
    session.add(user_msg)
    session.flush()

    if is_free_chat:
        src_query = select(KnowledgeSource).where(KnowledgeSource.user_id == user.id)
    else:
        src_query = select(KnowledgeSource).where(
            KnowledgeSource.user_id == user.id,
            KnowledgeSource.pillar_id == req.pillar_id,
        )
    all_pillar_sources = list(session.exec(src_query).all())
    if req.source_ids is not None:
        id_set = set(req.source_ids)
        active_sources = [s for s in all_pillar_sources if s.id in id_set]
    else:
        active_sources = [s for s in all_pillar_sources if s.is_active]

    retrieval_query = " ".join((prior_user_messages[-2:] + [req.message]))
    notebook_block, candidate_citations = retrieve_notebook_context(active_sources, retrieval_query, max_chunks=8)

    parsed_turn: Optional[GeminiExpertTurnSchema] = None
    engine_used = "python_expert_fallback"
    last_ai_error: Optional[str] = None

    client = None
    try:
        client = get_genai_client()
    except Exception as sdk_exc:
        last_ai_error = str(sdk_exc)
        logger.warning(f"Không khởi tạo được Gemini/Vertex Client: {sdk_exc}")

    if client is not None:
        from google.genai import types

        deadline_target = req.deadline or (req.start_date + timedelta(days=90))
        history_transcript = "\n".join(
            f"{'NGƯỜI DÙNG' if m.role == 'user' else 'CHUYÊN GIA'}: {m.content[:1000]}"
            for m in prior_msgs[-10:]
        )

        priority_budget_directive = (
            f"PHÂN BỔ ƯU TIÊN TỪ LIFE AUDIT:\n"
            f"- Trụ cột '{pillar.name}' đang được người dùng xếp mức: {snapshot['audit_priority_label']}.\n"
            f"- Ngân sách thời gian khuyên dùng cho trụ cột này: ~{snapshot['recommended_pillar_daily_minutes']} phút/ngày "
            f"({snapshot['pillar_share_percent']}% trong tổng quỹ rảnh {snapshot['free_hours_per_day']}h/ngày).\n"
            + (
                f"- LƯU Ý QUAN TRỌNG: Người dùng đang đặt trọng tâm cao hơn ở [{', '.join(snapshot['other_focus_pillars'])}]. "
                f"Do đó hãy thiết kế kế hoạch ở trụ cột '{pillar.name}' vừa sức (~{snapshot['recommended_pillar_daily_minutes']} phút/ngày), "
                f"tránh chiếm hết thời gian của trụ cột Trọng tâm!"
                if snapshot["other_focus_pillars"] and snapshot["audit_priority"] != "focus"
                else "- Đây là trụ cột ưu tiên cao của người dùng, hãy thiết kế chiến lược sâu sắc, chất lượng nhất!"
            )
        )

        anti_naive_rules = (
            "QUY TẮC THỰC TẾ & PHÂN CẤP MỤC TIÊU (BẮT BUỘC TUÂN THỦ 100%):\n"
            "1. TUYỆT ĐỐI CẤM chia cơ học con số trong tên mục tiêu thành đơn vị vô nghĩa! "
            "(Ví dụ: CẤM nói 'mỗi tháng đạt 0.5 múi', CẤM nói 'mỗi tuần đạt 0.07 học bổng/đơn vị', CẤM nói 'mỗi tuần tăng 0.1 điểm GPA').\n"
            "2. Phải quy đổi sang HÀNH ĐỘNG ĐO LƯỜNG ĐƯỢC (Lead Metrics: buổi học sâu, buổi tập kháng lực, đề luyện, trang sách, % cột mốc).\n"
            "3. Khi tạo `proposed_plan`:\n"
            "   - `suggested_title`: Tiêu đề mục tiêu lớn rõ ràng, chuyên nghiệp.\n"
            "   - `suggested_title`: GIỮ NGUYÊN VĂN tên mục tiêu lớn mà người dùng đã nêu, TUYỆT ĐỐI KHÔNG tự ý đổi tên hoặc viết lại thành tiêu đề khác.\n"
            "   - `strategy_overview`: Giải thích cụ thể 1 ngày làm gì, bao nhiêu phút, dùng phương pháp khoa học nào.\n"
            "   - `monthly_roadmap`: Chia thành các Tháng (tiêu đề từng tháng là định hướng giai đoạn lớn, từ nền tảng -> tăng tốc -> về đích).\n"
            "   - `weekly_roadmap`: Chia nhỏ từng Tháng thành 4–8 Tuần cụ thể (mỗi tuần làm trọng tâm gì).\n"
            "   - `daily_sample_tasks`: 3–4 đầu việc HÀNH ĐỘNG CỤ THỂ TRONG NGÀY (học môn gì/chương gì, tập nhóm cơ nào, bằng phương pháp gì ghi vào `method_guide`, bao nhiêu phút). "
            "TUYỆT ĐỐI KHÔNG lặp lại nguyên câu mục tiêu ban đầu của người dùng làm tên task ngày!"
        )

        turn_stage_directive = (
            "BẮT BUỘC SINH BẢN ĐỀ XUẤT KẾ HOẠCH NGAY (`force_generate_plan=True`): "
            "Hãy trả lời tự nhiên, chi tiết như Gemini trên web/app (nêu rõ lịch học/tập mỗi ngày, phương pháp cụ thể), "
            "để `discovery_form=[]`, đặt `discovery_stage='plan_generated'`, `readiness_score=95` và điền đầy đủ `proposed_plan`!"
            if req.force_generate_plan
            else (
                "LUỒNG HỘI THOẠI TỰ NHIÊN & THĂM DÒ THÔNG MINH:\n"
                "- Nếu người dùng MỚI nêu mục tiêu lần đầu và chưa cung cấp thông tin nền tảng (VD muốn đạt học bổng KKHT nhưng chưa rõ GPA hiện tại, điều kiện trường, môn học nặng, thời gian tự học; "
                "hoặc muốn giảm mỡ/6 múi nhưng chưa rõ thể trạng, tập ở gym hay nhà, số buổi/tuần): "
                "Hãy phản hồi thân thiện, nhận định ngắn gọn về mục tiêu, để `proposed_plan = null`, đặt `discovery_stage='discovering'`, "
                "và tạo mảng `discovery_form` gồm **3 đến 4 câu hỏi thăm dò cực kỳ sát với mục tiêu đó** (mỗi câu có `question`, `placeholder`, và 3 `suggested_options` gợi ý trắc nghiệm để người dùng chọn nhanh hoặc tự điền).\n"
                "- Nếu người dùng ĐÃ trả lời bảng câu hỏi thăm dò (hoặc đã trao đổi đủ thông tin) HOẶC đang yêu cầu điều chỉnh bản kế hoạch: "
                "Hãy trình bày đề xuất cá nhân hóa thật trực quan, chi tiết trong `expert_reply_markdown` (giống trải nghiệm chat với Gemini: giải thích 1 ngày học/tập bao lâu, học gì, phương pháp gì), "
                "để `discovery_form=[]`, đặt `discovery_stage='plan_generated'`, `readiness_score=95`, và điền đầy đủ `proposed_plan` (gồm cả `monthly_roadmap`, `weekly_roadmap`, `daily_sample_tasks`)!"
            )
        )

        source_directive = (
            f"{notebook_block}\n\n"
            "NGUỒN TÀI LIỆU NOTEBOOKLM ĐÍNH KÈM: Hãy ưu tiên phân tích kiến thức/giáo án từ tài liệu trên để cá nhân hóa cho người dùng, "
            "kèm trích dẫn vào `citations`."
            if notebook_block
            else "KHÔNG CÓ TÀI LIỆU ĐÍNH KÈM: Hãy dùng 100% kiến thức chuyên môn sâu của chuyên gia hàng đầu trong lĩnh vực này để tư vấn thực chất."
        )

        if is_free_chat:
            free_stage_directive = (
                "BẮT BUỘC SINH BẢN ĐỀ XUẤT KẾ HOẠCH NGAY (`force_generate_plan=True`): "
                "Hãy tổng hợp kế hoạch chi tiết từ cuộc trò chuyện trên vào `expert_reply_markdown` và điền đầy đủ `proposed_plan`, để `discovery_form=[]`, `discovery_stage='plan_generated'`, `readiness_score=95`."
                if req.force_generate_plan
                else (
                    "CHẾ ĐỘ CHAT TỰ DO: Hãy trả lời tự nhiên, trực tiếp, đầy đủ vào đúng câu hỏi của người dùng trong `expert_reply_markdown`. "
                    "Để `discovery_form=[]`, `proposed_plan=null`, `discovery_stage='discovering'`, `readiness_score=50`. "
                    "KHÔNG nhắc tới trụ cột Tài chính hay Life Audit trừ khi người dùng chủ động hỏi."
                )
            )
            system_instruction = (
                f"{persona['system_instruction']}\n"
                + (f"{anti_naive_rules}\n" if req.force_generate_plan else "")
                + "Giao tiếp bằng tiếng Việt tự nhiên, rõ ràng, trình bày Markdown đẹp mắt."
            )
            user_prompt = f"""
=== NGỮ CẢNH NGƯỜI DÙNG ===
- Họ tên: {snapshot['full_name']} | Vai trò/Nghề nghiệp: {snapshot['occupation']}
{source_directive if notebook_block else ''}

=== LỊCH SỬ TRÒ CHUYỆN ===
{history_transcript or '(Lượt mở đầu)'}

=== TIN NHẮN MỚI CỦA NGƯỜI DÙNG ===
"{req.message}"

=== CHỈ DẪN LƯỢT NÀY ===
{free_stage_directive}
"""
        else:
            system_instruction = (
                f"{persona['system_instruction']}\n"
                f"{anti_naive_rules}\n"
                "Giao tiếp bằng tiếng Việt tự nhiên, sắc sảo, trình bày Markdown đẹp mắt như ứng dụng Gemini chính thức."
            )

            user_prompt = f"""
=== HỒ SƠ CÁ NHÂN & ƯU TIÊN LIFE AUDIT CỦA NGƯỜI DÙNG ===
- Họ tên: {snapshot['full_name']} | Vai trò/Nghề nghiệp: {snapshot['occupation']}
- Tình trạng sức khỏe: {snapshot['health_summary']}
- Quỹ giờ rảnh tổng: {snapshot['free_hours_per_day']} giờ/ngày ({snapshot['daily_limit_minutes']} phút) | Ngày nghỉ: {', '.join(snapshot['rest_days_labels']) or 'Chủ nhật'}
- Hiện trạng Life Audit trụ cột {pillar.name}: Điểm {snapshot['audit_score'] or 6}/10 | "{snapshot['audit_current_state']}" | Mong muốn: "{snapshot['audit_gap']}"
{priority_budget_directive}
- Dữ liệu đã thu thập từ các lượt trước: {json.dumps(extracted_ctx, ensure_ascii=False)}
- Khung thời gian dự kiến: {req.start_date} đến {deadline_target} | Hard Habit: {req.is_hard_habit}

{source_directive}

=== LỊCH SỬ TRÒ CHUYỆN ===
{history_transcript or '(Lượt mở đầu)'}

=== TIN NHẮN MỚI CỦA NGƯỜI DÙNG ===
"{req.message}"

=== CHỈ DẪN LƯỢT NÀY ===
{turn_stage_directive}
"""
        for attempt in range(2):
            try:
                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL_TEXT,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        response_schema=GeminiExpertTurnSchema,
                        temperature=0.35,
                    ),
                )
                parsed_turn = GeminiExpertTurnSchema.model_validate_json(response.text)
                engine_used = f"gemini_ai ({snapshot['ai_key_mode']})"
                last_ai_error = None
                break
            except Exception as inner_exc:
                last_ai_error = str(inner_exc)
                logger.warning(f"Gemini Expert Coach attempt {attempt + 1} lỗi: {inner_exc}")

    if parsed_turn is None:
        parsed_turn, engine_used = _build_fallback_expert_turn(
            req=req,
            user=user,
            pillar=pillar,
            persona=persona,
            snapshot=snapshot,
            prior_user_messages=prior_user_messages,
            extracted_ctx=extracted_ctx,
            active_sources=active_sources,
            candidate_citations=candidate_citations,
        )

    for item in parsed_turn.extracted_facts:
        if item.key.strip() and item.value.strip():
            extracted_ctx[item.key.strip()] = item.value.strip()

    capacity_warning = None
    draft_dict = None
    if parsed_turn.proposed_plan is not None:
        parsed_turn.proposed_plan.needs_clarification = False
        draft_dict = parsed_turn.proposed_plan.model_dump()
        est_min = (
            sum(t.estimated_minutes for t in parsed_turn.proposed_plan.daily_sample_tasks[:2])
            if parsed_turn.proposed_plan.daily_sample_tasks
            else int(snapshot["recommended_pillar_daily_minutes"])
        )
        deadline_check = req.deadline or (req.start_date + timedelta(days=90))
        capacity_warning = check_user_capacity(
            session=session,
            user=user,
            start_date=req.start_date,
            end_date=min(deadline_check, req.start_date + timedelta(days=14)),
            additional_daily_minutes=min(est_min, 90),
        )
        chat_session.latest_draft_json = json.dumps(
            {
                "draft": draft_dict,
                "capacity_warning": capacity_warning,
                "start_date": str(req.start_date),
                "deadline": str(deadline_check),
            },
            ensure_ascii=False,
        )
    elif chat_session.latest_draft_json:
        try:
            saved_bundle = json.loads(chat_session.latest_draft_json)
            draft_dict = saved_bundle.get("draft")
            capacity_warning = saved_bundle.get("capacity_warning")
        except Exception:
            pass

    chat_session.extracted_context_json = json.dumps(extracted_ctx, ensure_ascii=False)
    chat_session.updated_at = utc_now()
    if is_free_chat and chat_session.title.strip().lower() == "chat tự do" and req.message.strip():
        chat_session.title = f"💬 {req.message.strip()[:72]}"
    elif chat_session.title.startswith(("Phiên tư vấn", "Tư vấn cùng")) and req.message.strip():
        chat_session.title = req.message.strip()[:80]
    session.add(chat_session)

    citations_dump = [c.model_dump() for c in parsed_turn.citations]
    discovery_form_dump = [q.model_dump() for q in parsed_turn.discovery_form[:5]]
    quick_and_followups = {
        "discovery_form": discovery_form_dump,
        "follow_up_questions": parsed_turn.follow_up_questions[:4],
        "quick_replies": parsed_turn.quick_replies[:4],
        "readiness_score": parsed_turn.readiness_score,
        "discovery_stage": parsed_turn.discovery_stage,
        "engine_used": engine_used,
        "ai_error_hint": last_ai_error[:180] if last_ai_error else None,
    }
    assistant_msg = ExpertChatMessage(
        session_id=chat_session.id,
        role="assistant",
        content=parsed_turn.expert_reply_markdown,
        citations_json=json.dumps(citations_dump, ensure_ascii=False),
        follow_up_questions_json=json.dumps(quick_and_followups, ensure_ascii=False),
    )
    session.add(assistant_msg)
    session.commit()
    session.refresh(chat_session)
    session.refresh(assistant_msg)

    return {
        "session_id": chat_session.id,
        "session_title": chat_session.title,
        "pillar_id": req.pillar_id,
        "engine_used": engine_used,
        "ai_error_hint": last_ai_error[:180] if last_ai_error else None,
        "persona": {
            "expert_title": persona["expert_title"],
            "expert_role_badge": persona["expert_role_badge"],
            "icon": persona["icon"],
        },
        "message": {
            "id": assistant_msg.id,
            "role": "assistant",
            "content": assistant_msg.content,
            "citations": citations_dump,
            "discovery_form": discovery_form_dump,
            "follow_up_questions": parsed_turn.follow_up_questions[:4],
            "quick_replies": parsed_turn.quick_replies[:4],
            "readiness_score": parsed_turn.readiness_score,
            "discovery_stage": parsed_turn.discovery_stage,
            "engine_used": engine_used,
            "created_at": assistant_msg.created_at.isoformat(),
        },
        "extracted_context": extracted_ctx,
        "active_sources_count": len(active_sources),
        "proposed_plan": draft_dict,
        "capacity_warning": capacity_warning,
    }
