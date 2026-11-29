"""
Kiểm thử tích hợp toàn diện:
1. Onboarding kèm Trắc nghiệm Life Audit 4 trụ cột & phân bổ ngân sách thời gian theo độ ưu tiên.
2. Đặt mục tiêu 'Đạt học bổng KKHT kì 2' -> AI hiện Bảng câu hỏi thăm dò (GPA, điều kiện trường, môn học, lịch rảnh)
   -> Lên Bản đề xuất chi tiết -> Phân rã Tháng -> Tuần -> Hành động cụ thể hôm nay (không bị '0.07 đơn vị' hay lặp câu gốc).
3. Đặt mục tiêu '6 múi' -> Không chia ngô nghê '0.5 múi', quy đổi thành tập kháng lực + dinh dưỡng thực tế.
4. Nộp minh chứng xác thực hoàn thành nhiệm vụ hôm nay & Xóa mục tiêu cũ.
"""
import io
import zipfile
from datetime import date, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.core.db import init_db

init_db()
client = TestClient(app)


def _make_sample_docx_bytes(paragraphs: list[str]) -> bytes:
    buf = io.BytesIO()
    body_xml = "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{body_xml}</w:body></w:document>"
    )
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", doc_xml.encode("utf-8"))
    return buf.getvalue()


def test_expert_coach_and_notebook_sources_end_to_end():
    # 1. Đăng ký tài khoản mới
    reg_res = client.post(
        "/auth/register",
        json={
            "email": "student_kkht_tester@personalos.vn",
            "full_name": "Nguyễn Việt Dũng",
            "password": "password123",
        },
    )
    assert reg_res.status_code == 200
    token = reg_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 2. Onboarding lần đầu: tích hợp luôn Trắc nghiệm ưu tiên 4 trụ cột (Ưu tiên Sức khỏe & Trí tuệ > Tài chính)
    onb_res = client.post(
        "/auth/onboarding",
        headers=headers,
        json={
            "occupation": "Sinh viên đại học",
            "main_goal": "Đạt học bổng KKHT và cải thiện thể hình",
            "interests": ["Đọc sách", "Thể thao / Chạy bộ"],
            "health_status": "healthy",
            "free_hours_per_day": 3.0,
            "rest_days": [6],
            "pillar_audits": [
                {"pillar_id": 3, "score": 6, "priority_group": "focus", "current_state": "Tập chưa đều", "gap": "Săn chắc cơ thể"},
                {"pillar_id": 2, "score": 6, "priority_group": "focus", "current_state": "Cần phương pháp học sâu", "gap": "Đạt Học bổng KKHT"},
                {"pillar_id": 1, "score": 5, "priority_group": "maintain", "current_state": "Đang đi học", "gap": "Quản lý chi tiêu"},
                {"pillar_id": 4, "score": 8, "priority_group": "maintain", "current_state": "Gia đình gắn kết", "gap": "Gọi điện cuối tuần"},
            ],
        },
    )
    assert onb_res.status_code == 200
    audit_latest = client.get("/audit/latest", headers=headers).json()["data"]
    budgets = {b["pillar_id"]: b["recommended_daily_minutes"] for b in audit_latest["pillar_budgets"]}
    # Sức khỏe (pillar 3, focus) phải được phân bổ nhiều thời gian hơn hẳn Tài chính (pillar 1, maintain)
    assert budgets[3] > budgets[1] * 2

    # 3. Kịch bản 1: Đặt mục tiêu 'Tôi muốn đạt học bổng KKHT kì 2' ở trụ cột Trí tuệ (id=2)
    t1 = client.post(
        "/expert/chat",
        headers=headers,
        json={
            "pillar_id": 2,
            "message": "tôi muốn đạt học bổng kkht kì 2",
            "force_generate_plan": False,
            "start_date": str(date.today()),
            "deadline": str(date.today() + timedelta(days=90)),
        },
    )
    assert t1.status_code == 200
    t1_data = t1.json()["data"]
    sid_study = t1_data["session_id"]
    # Lượt 1 bắt buộc trả về Bảng câu hỏi thăm dò (GPA, điều kiện học bổng, môn học...) và CHƯA vội chốt kế hoạch
    disc_form = t1_data["message"]["discovery_form"]
    assert len(disc_form) >= 3
    assert any("gpa" in q["question"].lower() or "học bổng" in q["question"].lower() for q in disc_form)

    # Trả lời bảng thăm dò -> Nhận Bản đề xuất chi tiết (chưa lưu DB)
    t2 = client.post(
        "/expert/chat",
        headers=headers,
        json={
            "session_id": sid_study,
            "pillar_id": 2,
            "message": "GPA hiện tại 3.3, trường cần >= 3.6 và ĐRL >= 85; kỳ 2 có Cấu trúc dữ liệu và Giải tích 2 nặng nhất; tối học được 60 phút.",
            "force_generate_plan": True,
            "is_hard_habit": True,
            "start_date": str(date.today()),
            "deadline": str(date.today() + timedelta(days=90)),
        },
    )
    assert t2.status_code == 200
    plan_study = t2.json()["data"]["proposed_plan"]
    assert plan_study is not None
    assert len(plan_study["monthly_roadmap"]) >= 2
    assert len(plan_study["weekly_roadmap"]) >= 3
    assert len(plan_study["daily_sample_tasks"]) >= 2
    # Đảm bảo tuyệt đối không có kiểu '0.07 đơn vị' hay lặp nguyên câu nhập ban đầu
    for dt in plan_study["daily_sample_tasks"]:
        assert "0.07" not in dt["title"]
        assert dt["title"].strip().lower() != "tôi muốn đạt học bổng kkht kì 2"

    # Xác nhận lưu bản đề xuất -> Kiểm tra Cây mục tiêu 4 cấp & Nhiệm vụ HÔM NAY có mặt đầy đủ!
    conf_res = client.post(
        "/planner/confirm",
        headers=headers,
        json={
            "pillar_id": 2,
            "start_date": str(date.today()),
            "deadline": str(date.today() + timedelta(days=90)),
            "verification_level": "required",
            "confirmed_draft": plan_study,
        },
    )
    assert conf_res.status_code == 200
    study_goal_id = conf_res.json()["data"]["plan_summary"]["year_goal_id"]

    today_tasks = client.get("/tasks/today", headers=headers).json()["data"]
    assert len(today_tasks) >= 1
    assert all("0.07 đơn vị" not in t["title"] for t in today_tasks)

    # 4. Nộp minh chứng Nhật ký Active Recall để xác thực hoàn thành nhiệm vụ hôm nay
    first_task_id = today_tasks[0]["id"]
    ev_res = client.post(
        "/evidence/upload",
        headers=headers,
        data={
            "task_id": str(first_task_id),
            "evidence_type": "note",
            "text_or_url": "Đã học xong chương Cây nhị phân tìm kiếm bằng Active Recall và tự code giải 5 bài tập.",
        },
    )
    assert ev_res.status_code == 200
    assert ev_res.json()["data"]["status"] == "accepted"

    # 5. Kịch bản 2: Mục tiêu '6 múi' + Tài liệu DOCX đính kèm -> Không bao giờ chia '0.5 múi'
    docx_bytes = _make_sample_docx_bytes(["Giáo án Upper Lower 4 buổi kết hợp ăn đủ 1.8g protein/kg."])
    client.post(
        "/expert/sources/upload",
        headers=headers,
        data={"pillar_id": "3"},
        files={"file": ("six_pack_guide.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    abs_turn = client.post(
        "/expert/chat",
        headers=headers,
        json={
            "pillar_id": 3,
            "message": "Mình muốn tập lên 6 múi trong 3 tháng, tập phòng Gym 4 buổi/tuần",
            "force_generate_plan": True,
            "start_date": str(date.today()),
            "deadline": str(date.today() + timedelta(days=90)),
        },
    )
    assert abs_turn.status_code == 200
    abs_plan = abs_turn.json()["data"]["proposed_plan"]
    assert abs_plan is not None
    assert "0.5 múi" not in abs_plan["suggested_title"].lower()
    assert "múi" != abs_plan["unit"].lower()

    # 6. Kiểm tra xóa mục tiêu sạch sẽ
    del_res = client.delete(f"/goals/{study_goal_id}", headers=headers)
    assert del_res.status_code == 200
