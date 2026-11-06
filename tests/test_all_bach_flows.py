import io
from datetime import date, timedelta
from fastapi.testclient import TestClient
from app.main import app
from app.core.db import init_db
init_db()

client = TestClient(app)

def test_full_end_to_end_bach_backend():
    # 1. Health check
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["success"] is True

    # 2. Register & Login
    reg_res = client.post("/auth/register", json={
        "email": "bach_lead@personalos.vn",
        "full_name": "Bách Backend Lead",
        "password": "password123"
    })
    assert reg_res.status_code == 200
    token = reg_res.json()["data"]["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 3. Update Profile & Generate Telegram Code
    prof_res = client.put("/auth/me", headers=headers, json={
        "free_hours_per_day": 2.5,
        "rest_days": [6]
    })
    assert prof_res.status_code == 200
    tg_res = client.post("/auth/telegram-link-code", headers=headers)
    assert tg_res.status_code == 200
    assert len(tg_res.json()["data"]["telegram_link_code"]) == 6

    # 4. Pillars & Life Audit
    pillars_res = client.get("/pillars", headers=headers)
    assert len(pillars_res.json()["data"]) >= 4

    audit_res = client.post("/audit", headers=headers, json={
        "items": [
            {"pillar_id": 1, "score": 7, "current_state": "Ổn định", "gap": "", "priority_group": "focus"},
            {"pillar_id": 2, "score": 4, "current_state": "Ít đọc sách", "gap": "Thiếu kiến thức hệ thống", "priority_group": "focus"},
            {"pillar_id": 3, "score": 6, "current_state": "Tập 2 buổi/tuần", "gap": "", "priority_group": "maintain"},
            {"pillar_id": 4, "score": 8, "current_state": "Gắn kết tốt", "gap": "", "priority_group": "develop"}
        ]
    })
    assert audit_res.status_code == 200
    assert audit_res.json()["data"]["summary"]["focus_pillars_count"] == 2

    # 5. Tạo mục tiêu năm ("Đọc 48 quyển sách/năm") & Phân rã Năm -> Tháng -> Tuần -> Ngày
    today_str = str(date.today())
    end_str = str(date.today() + timedelta(days=360))
    goal_res = client.post("/goals", headers=headers, json={
        "pillar_id": 2,
        "title": "Đọc 48 quyển sách trong năm",
        "goal_type": "measurable",
        "target_value": 48,
        "unit": "quyển",
        "start_date": today_str,
        "deadline": end_str,
        "verification_level": "required"
    })
    assert goal_res.status_code == 200
    year_goal_id = goal_res.json()["data"]["year_goal_id"]

    # 6. Khóa mục tiêu & Kiểm tra chặn sửa trực tiếp + Sửa có kiểm soát (/revise)
    lock_res = client.post(f"/goals/{year_goal_id}/lock", headers=headers)
    assert lock_res.status_code == 200

    blocked_put = client.put(f"/goals/{year_goal_id}", headers=headers, json={
        "pillar_id": 2,
        "title": "Sửa chui không lý do",
        "goal_type": "measurable",
        "target_value": 10,
        "unit": "quyển",
        "start_date": today_str,
        "deadline": end_str
    })
    assert blocked_put.status_code == 403

    revise_res = client.post(f"/goals/{year_goal_id}/revise", headers=headers, json={
        "reason": "Lịch học kỳ mới tăng tải nên điều chỉnh từ 48 xuống 36 quyển",
        "new_target_value": 36
    })
    assert revise_res.status_code == 200
    assert revise_res.json()["data"]["new_version"] == 2

    revs_list = client.get(f"/goals/{year_goal_id}/revisions", headers=headers)
    assert len(revs_list.json()["data"]) == 2

    # 7. Dashboard & Truy xuất nguồn gốc (Task -> Tuần -> Tháng -> Năm -> Trụ cột)
    dash_res = client.get(f"/dashboard?target_date={today_str}", headers=headers)
    assert dash_res.status_code == 200
    today_tasks = dash_res.json()["data"]["today_tasks"]
    assert len(today_tasks) >= 1
    first_task_id = today_tasks[0]["id"]
    assert len(today_tasks[0]["lineage_breadcrumb"]) >= 4

    # 8. Upload Bằng chứng: Ảnh mờ -> needs_supplement -> Khiếu nại/Bổ sung (/appeal) -> Cộng dồn tiến độ
    blurry_file = ("blurry_photo.jpg", io.BytesIO(b"blurry_image_content_test_1234567890"), "image/jpeg")
    ev_blur = client.post(
        "/evidence/upload",
        headers=headers,
        data={"task_id": str(first_task_id), "evidence_type": "image"},
        files={"file": blurry_file}
    )
    assert ev_blur.status_code == 200
    assert ev_blur.json()["data"]["status"] == "needs_supplement"
    ev_id = ev_blur.json()["data"]["evidence_id"]

    # Chống nộp trùng ảnh (SHA-256 duplicate)
    dup_file = ("blurry_photo_copy.jpg", io.BytesIO(b"blurry_image_content_test_1234567890"), "image/jpeg")
    ev_dup = client.post(
        "/evidence/upload",
        headers=headers,
        data={"task_id": str(first_task_id), "evidence_type": "image"},
        files={"file": dup_file}
    )
    assert ev_dup.status_code == 409

    # Khiếu nại / bổ sung bằng chứng
    appeal_res = client.post(f"/evidence/{ev_id}/appeal", headers=headers, json={
        "appeal_note": "Đã đọc xong chương 1 và bổ sung ghi chú tóm tắt đầy đủ."
    })
    assert appeal_res.status_code == 200
    assert appeal_res.json()["data"]["status"] == "accepted"

    # 9. AI Planner (/planner/draft -> /planner/confirm) & Replan chống dồn việc
    draft_res = client.post("/planner/draft", headers=headers, json={
        "pillar_id": 1,
        "raw_goal_statement": "Xây dựng hoàn thiện dự án AI Personal OS trong 21 ngày",
        "start_date": today_str,
        "deadline": str(date.today() + timedelta(days=21))
    })
    assert draft_res.status_code == 200
    draft_data = draft_res.json()["data"]["draft"]
    assert draft_data["goal_type"] == "project"

    confirm_res = client.post("/planner/confirm", headers=headers, json={
        "pillar_id": 1,
        "start_date": today_str,
        "deadline": str(date.today() + timedelta(days=21)),
        "verification_level": "encouraged",
        "confirmed_draft": draft_data
    })
    assert confirm_res.status_code == 200

    replan_res = client.post("/planner/replan", headers=headers, json={
        "goal_id": year_goal_id,
        "reason_type": "no_time",
        "reason_detail": "Bận thi giữa kỳ 2 ngày"
    })
    assert replan_res.status_code == 200
    assert len(replan_res.json()["data"]["options"]) == 3
