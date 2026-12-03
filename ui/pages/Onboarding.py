import streamlit as st

st.set_page_config(
    page_title="Khảo sát cá nhân & Life Audit · AI Personal OS",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

from ui import (
    FREE_HOURS_CHOICES,
    HEALTH_OPTIONS,
    INTEREST_OPTIONS,
    OCCUPATION_CHOICES,
    PILLAR_QUIZ_BANK,
    PRIORITY_GROUP_LABELS,
    first_name,
    page_heading,
    require_login,
    resolve_quiz_key,
    setup_page,
)

# Không tự redirect lặp lại chính trang Onboarding
setup_page(enforce_onboarding=False)

if not require_login():
    st.stop()

api = st.session_state.api_client
user = st.session_state.get("user") or {}
allow_retake = st.session_state.get("force_retake_onboarding", False)

if user.get("onboarding_completed") is not False and not allow_retake:
    st.switch_page("streamlit_app.py")

try:
    pillars = api.get_pillars()
except Exception:
    pillars = [
        {"id": 1, "code": "finance", "name": "Tài chính & Sự nghiệp"},
        {"id": 2, "code": "intellect", "name": "Trí tuệ & Tri thức"},
        {"id": 3, "code": "health", "name": "Sức khỏe"},
        {"id": 4, "code": "family", "name": "Gia đình & Quan hệ"},
    ]

default_pillars = [p for p in pillars if p.get("user_id") is None][:4] or pillars[:4]

TOTAL_STEPS = 3
STEP_TITLES = [
    "Vai trò & Quỹ thời gian rảnh",
    "Trắc nghiệm Life Audit & Mức độ ưu tiên 4 Trụ cột",
    "Thể trạng & Hoàn tất cá nhân hóa",
]

st.session_state.setdefault("onboarding_step", 0)
st.session_state.setdefault("onboarding_answers", {})

answers = st.session_state.onboarding_answers
step = st.session_state.onboarding_step

page_heading(
    "LIFE AUDIT & PERSONALIZATION",
    f"Chào {first_name(user)}, thiết lập bản đồ ưu tiên của bạn",
    "Chỉ mất 1 phút chọn trắc nghiệm nhanh. AI sẽ dựa trên thứ tự ưu tiên 4 trụ cột và quỹ giờ rảnh của bạn "
    "để phân bổ thời gian, năng lượng hợp lý nhất cho mọi mục tiêu về sau.",
)

_, center, _ = st.columns([0.22, 2.56, 0.22])
with center:
    st.markdown(
        f'<div class="survey-step">Bước {step + 1}/{TOTAL_STEPS} · {STEP_TITLES[step]}</div>',
        unsafe_allow_html=True,
    )
    st.progress((step + 1) / TOTAL_STEPS)

    # ==========================================================
    # BƯỚC 1: VAI TRÒ & QUỸ THỜI GIAN RẢNH (TRẮC NGHIỆM CHỌN NHANH)
    # ==========================================================
    if step == 0:
        with st.container(border=True):
            st.markdown("### 1 · Bạn đang ở giai đoạn nào và có bao nhiêu thời gian rảnh?")
            st.caption("Chọn phương án gần nhất với lịch sinh hoạt hiện tại của bạn.")

            saved_occ_choice = answers.get("occ_choice", OCCUPATION_CHOICES[0])
            occ_choice = st.radio(
                "Vai trò / Công việc chính hiện tại của bạn",
                options=OCCUPATION_CHOICES,
                index=OCCUPATION_CHOICES.index(saved_occ_choice) if saved_occ_choice in OCCUPATION_CHOICES else 0,
                key="onb_occ_radio",
            )
            custom_occ = ""
            if "Khác" in occ_choice:
                custom_occ = st.text_input(
                    "Nhập nghề nghiệp / vai trò của bạn",
                    value=answers.get("custom_occ", ""),
                    placeholder="VD: Bác sĩ nội trú, Quản lý cửa hàng...",
                )

            hours_list = list(FREE_HOURS_CHOICES.keys())
            saved_hours = float(answers.get("free_hours_per_day", 2.5))
            picked_hours = st.radio(
                "Quỹ thời gian rảnh mỗi ngày bạn có thể dành cho phát triển bản thân",
                options=hours_list,
                index=hours_list.index(saved_hours) if saved_hours in hours_list else 1,
                format_func=lambda h: FREE_HOURS_CHOICES[h],
                key="onb_hours_radio",
            )

            day_labels = {
                5: "Thứ 7",
                6: "Chủ nhật",
                0: "Thứ 2",
                1: "Thứ 3",
                2: "Thứ 4",
                3: "Thứ 5",
                4: "Thứ 6",
            }
            saved_rest = answers.get("rest_days", [6])
            picked_rest = st.pills(
                "Ngày nghỉ cố định trong tuần (không xếp lịch nặng vào ngày này)",
                options=list(day_labels.keys()),
                default=[d for d in saved_rest if d in day_labels],
                selection_mode="multi",
                format_func=lambda d: day_labels[d],
                key="onb_rest_pills",
            )

            if st.button("Tiếp tục sang Đánh giá 4 Trụ cột →", type="primary", width="stretch"):
                clean_occ = (
                    custom_occ.strip()
                    if "Khác" in occ_choice
                    else occ_choice.split(" ", 1)[-1].strip()
                )
                if len(clean_occ) < 2:
                    st.warning("Vui lòng nhập vai trò / nghề nghiệp của bạn.")
                else:
                    answers["occ_choice"] = occ_choice
                    answers["custom_occ"] = custom_occ
                    answers["occupation"] = clean_occ
                    answers["free_hours_per_day"] = float(picked_hours)
                    answers["rest_days"] = list(picked_rest or [])
                    st.session_state.onboarding_step = 1
                    st.rerun()

    # ==========================================================
    # BƯỚC 2: TRẮC NGHIỆM LIFE AUDIT & THỨ TỰ ƯU TIÊN 4 TRỤ CỘT
    # ==========================================================
    elif step == 1:
        st.info(
            "💡 **Nguyên tắc cá nhân hóa:** Hãy chọn **1–2 trụ cột làm ☄️ Trọng tâm ưu tiên #1**. "
            "Khi lập kế hoạch, AI sẽ ưu tiên phân bổ phần lớn quỹ thời gian và năng lượng đẹp nhất trong ngày cho trụ cột Trọng tâm của bạn!"
        )

        saved_audits = answers.get("pillar_audits_map", {})
        current_audits_map = {}

        for idx, p in enumerate(default_pillars):
            pid = p["id"]
            qkey = resolve_quiz_key(p)
            bank = PILLAR_QUIZ_BANK[qkey]
            prev = saved_audits.get(pid, {})

            with st.container(border=True):
                st.markdown(f"### {bank['icon']} Trụ cột {idx + 1}: {p['name']}")

                default_prio = prev.get("priority_group") or ("focus" if idx in (1, 2) and idx == 2 else ("develop" if idx < 2 else "maintain"))
                prio_keys = list(PRIORITY_GROUP_LABELS.keys())
                picked_prio = st.segmented_control(
                    "Mức độ ưu tiên của bạn ở giai đoạn này",
                    options=prio_keys,
                    default=default_prio if default_prio in prio_keys else "develop",
                    format_func=lambda k: PRIORITY_GROUP_LABELS[k],
                    key=f"onb_prio_{pid}",
                ) or "develop"

                state_labels = [s[0] for s in bank["states"]]
                state_scores = {s[0]: s[1] for s in bank["states"]}
                prev_state = prev.get("current_state", state_labels[1] if len(state_labels) > 1 else state_labels[0])
                picked_state = st.radio(
                    "Câu nào mô tả đúng nhất hiện trạng của bạn?",
                    options=state_labels,
                    index=state_labels.index(prev_state) if prev_state in state_labels else 0,
                    key=f"onb_state_{pid}",
                )

                gap_options = bank["gaps"]
                prev_gap = prev.get("gap", gap_options[0])
                picked_gap = st.selectbox(
                    "Hướng cải thiện bạn mong muốn nhất ở trụ cột này",
                    options=gap_options,
                    index=gap_options.index(prev_gap) if prev_gap in gap_options else 0,
                    key=f"onb_gap_{pid}",
                )

                current_audits_map[pid] = {
                    "pillar_id": pid,
                    "pillar_name": p["name"],
                    "score": state_scores.get(picked_state, 6),
                    "priority_group": picked_prio,
                    "current_state": picked_state,
                    "gap": picked_gap,
                }

        # Hiển thị trực quan tỷ trọng phân bổ thời gian dự kiến của AI ngay lập tức
        weights_map = {"focus": 3.0, "develop": 1.8, "maintain": 0.8}
        total_min = int(float(answers.get("free_hours_per_day", 2.5)) * 60)
        tot_w = sum(weights_map[v["priority_group"]] for v in current_audits_map.values()) or 1.0

        with st.container(border=True):
            st.markdown("#### 📊 Dự kiến cách AI phân bổ quỹ thời gian rảnh mỗi ngày của bạn")
            b_cols = st.columns(len(current_audits_map))
            for col, item in zip(b_cols, current_audits_map.values()):
                w = weights_map[item["priority_group"]]
                mins = int(round((w / tot_w) * total_min))
                pct = int(round((w / tot_w) * 100))
                col.metric(
                    label=item["pillar_name"],
                    value=f"{mins} phút/ngày",
                    delta=f"{pct}% quỹ giờ · {PRIORITY_GROUP_LABELS[item['priority_group']].split()[0]}",
                )

        c_back, c_next = st.columns(2)
        with c_back:
            if st.button("← Quay lại Bước 1", width="stretch"):
                answers["pillar_audits_map"] = current_audits_map
                st.session_state.onboarding_step = 0
                st.rerun()
        with c_next:
            if st.button("Tiếp tục sang Bước cuối →", type="primary", width="stretch"):
                answers["pillar_audits_map"] = current_audits_map
                st.session_state.onboarding_step = 2
                st.rerun()

    # ==========================================================
    # BƯỚC 3: THỂ TRẠNG, SỞ THÍCH & HOÀN TẤT LƯU HỒ SƠ
    # ==========================================================
    else:
        with st.container(border=True):
            st.markdown("### 3 · Thể trạng sức khỏe & Sở thích cá nhân")
            health_codes = list(HEALTH_OPTIONS.keys())
            cur_h = answers.get("health_status", "healthy")
            picked_health = st.radio(
                "Tình trạng sức khỏe tổng quát hiện tại của bạn",
                options=health_codes,
                index=health_codes.index(cur_h) if cur_h in health_codes else 0,
                format_func=lambda c: HEALTH_OPTIONS[c],
                key="onb_health_radio",
            )

            picked_interests = st.pills(
                "Sở thích giúp bạn giải tỏa căng thẳng (chọn nhiều)",
                options=INTEREST_OPTIONS,
                default=[i for i in answers.get("interests", ["Đọc sách", "Thể thao / Chạy bộ"]) if i in INTEREST_OPTIONS],
                selection_mode="multi",
                key="onb_interests_pills",
            )

            health_note = st.text_input(
                "Lưu ý riêng về sức khỏe hoặc lịch sinh hoạt (không bắt buộc)",
                value=answers.get("health_note", ""),
                placeholder="VD: Hay mỏi lưng do ngồi lâu, chỉ rảnh buổi tối sau 19h30...",
            )

            # Tự động tổng hợp định hướng chính từ các trụ cột Trọng tâm đã chọn ở Bước 2
            audits_list = list((answers.get("pillar_audits_map") or {}).values())
            focus_items = [a for a in audits_list if a["priority_group"] == "focus"] or audits_list[:2]
            auto_main_goal = "; ".join(f"{a['pillar_name']}: {a['gap']}" for a in focus_items)

            main_goal_text = st.text_area(
                "Định hướng trọng tâm giai đoạn tới (AI đã tổng hợp sẵn từ lựa chọn của bạn, có thể sửa tùy ý)",
                value=answers.get("main_goal") or auto_main_goal,
                height=85,
            )

            c_back, c_finish = st.columns(2)
            with c_back:
                if st.button("← Quay lại Bước 2", width="stretch"):
                    answers.update(
                        health_status=picked_health,
                        interests=list(picked_interests or []),
                        health_note=health_note,
                        main_goal=main_goal_text,
                    )
                    st.session_state.onboarding_step = 1
                    st.rerun()
            with c_finish:
                if st.button("✅ Hoàn tất & Bắt đầu Cá nhân hóa cùng AI", type="primary", width="stretch"):
                    payload = {
                        "occupation": answers.get("occupation", "Sinh viên / Người đi làm"),
                        "main_goal": main_goal_text.strip() or auto_main_goal or "Phát triển bản thân cân bằng",
                        "interests": list(picked_interests or []),
                        "health_status": picked_health,
                        "health_note": health_note.strip() or None,
                        "free_hours_per_day": float(answers.get("free_hours_per_day", 2.5)),
                        "rest_days": answers.get("rest_days", [6]),
                        "pillar_audits": [
                            {
                                "pillar_id": a["pillar_id"],
                                "score": a["score"],
                                "priority_group": a["priority_group"],
                                "current_state": a["current_state"],
                                "gap": a["gap"],
                            }
                            for a in audits_list
                        ],
                    }
                    try:
                        saved = api.complete_onboarding(payload)
                    except Exception as exc:
                        st.error(f"Không lưu được khảo sát: {exc}")
                    else:
                        st.session_state.user = {**user, **(saved or {}), "onboarding_completed": True}
                        st.session_state.pop("onboarding_answers", None)
                        st.session_state.pop("onboarding_step", None)
                        st.session_state.pop("force_retake_onboarding", None)
                        st.switch_page("pages/AI_Planner.py")
