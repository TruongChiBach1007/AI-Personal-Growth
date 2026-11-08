import io
import os
from datetime import date, timedelta
from fastapi.testclient import TestClient

# Xóa DB cũ trước khi import để luôn sạch 100% khi chạy pytest nhiều lần
if os.path.exists("personal_os_dev.db"):
    try:
        os.remove("personal_os_dev.db")
    except OSError:
        pass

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
        "free_hours_per_day": 3.0,
        "rest_days": [6]
    })
    assert prof_res.status_code == 200
    tg_res = client.post("/auth/telegram-link-code", headers=headers)
    assert tg_res.status_code == 200

    # 4. Catalogs (4 trụ cột mặc định + người dùng tự tạo thêm Catalog riêng)
    custom_cat = client.post("/pillars", headers=headers, json={
        "code": "coding_ai",
        "name": "Dự án Lập trình & AI",
        "description": "Catalog riêng cho các dự án phần mềm"
    })
    assert custom_cat.status_code == 200
    pillars_res = client.get("/pillars", headers=headers)
    assert len(pillars_res.json()["data"]) >= 5

    # 5. Tạo mục tiêu Đọc sách thường (Measurable - Elastic, nằm ở Catalog 3 - Sức khỏe/Học tập)
    today_str = str(date.today())
    end_str = str(date.today() + timedelta(days=360))
    goal_res = client.post("/goals", headers=headers, json={
        "pillar_id": 3,
        "title": "Đọc 48 quyển sách trong năm",
        "goal_type": "measurable",
        "target_value": 48,
        "unit": "quyển",
        "is_hard_habit": False,
        "daily_throughput_limit": 50.0,
        "start_date": today_str,
        "deadline": end_str,
        "verification_level": "required"
    })
    assert goal_res.status_code == 200
    year_goal_id = goal_res.json()["data"]["year_goal_id"]

    # 6. [TÍNH NĂNG MỚI: HARD HABIT] Tạo lịch Tập Gym 5b/tuần (is_hard_habit=True) cùng trong Catalog 3
    gym_res = client.post("/goals", headers=headers, json={
        "pillar_id": 3,
        "title": "Đi tập Gym 5 buổi/tuần",
        "goal_type": "habit",
        "target_value": 260,
        "unit": "buổi",
        "frequency_per_week": 5,
        "is_hard_habit": True,
        "start_date": today_str,
        "deadline": end_str
    })
    assert gym_res.status_code == 200
    assert gym_res.json()["data"]["is_hard_habit"] is True

    # 7. Kiểm tra Dashboard: Nhiệm vụ Hard Habit (Tập Gym) phải được ưu tiên ghim lên ĐẦU danh sách và đầu Catalog 3
    dash_res = client.get(f"/dashboard?target_date={today_str}", headers=headers)
    assert dash_res.status_code == 200
    today_tasks = dash_res.json()["data"]["today_tasks"]
    assert len(today_tasks) >= 2
    assert today_tasks[0]["is_hard_habit"] is True
    assert "Gym" in today_tasks[0]["title"]

    # Kiểm tra trong mục Catalog 3 (tasks_by_catalog): Hard Habit nằm trong pinned_hard_habits
    cat_3 = next(c for c in dash_res.json()["data"]["tasks_by_catalog"] if c["catalog_id"] == 3)
    assert len(cat_3["pinned_hard_habits"]) >= 1
    assert cat_3["all_sorted_tasks"][0]["is_hard_habit"] is True

    # 8. [BÀI TOÁN 1: QUYỂN SÁCH 1.000 TRANG / MỖI NGÀY CHỈ ĐỌC 50 TRANG]
    heavy_book_res = client.post("/planner/adapt-item-workload", headers=headers, json={
        "goal_id": year_goal_id,
        "item_title": "Sách Deep Learning Toàn Tập (1000 trang)",
        "actual_workload": 1000,
        "workload_unit": "trang",
        "daily_capacity": 50,
        "standard_unit_equivalent": 300,
        "start_date": today_str
    })
    assert heavy_book_res.status_code == 200
    hb_data = heavy_book_res.json()["data"]
    assert hb_data["required_workdays"] == 20  # 1000 / 50 = 20 ngày làm việc
    assert hb_data["equivalent_standard_units"] == 3.33  # Quy đổi tương đương 3.33 quyển chuẩn

    # 9. [BÀI TOÁN 2: CHÈN DỰ ÁN LẬP TRÌNH ĐỘT XUẤT 30 NGÀY & BẢO VỆ HARD HABIT]
    inject_res = client.post("/planner/inject-project", headers=headers, json={
        "pillar_id": 1,
        "project_title": "Dự án lập trình Web AI trong 30 ngày",
        "total_estimated_hours": 45.0,
        "start_date": today_str,
        "deadline_days": 30,
        "auto_throttle_elastic_tasks": True
    })
    assert inject_res.status_code == 200
    inj_data = inject_res.json()["data"]
    assert inj_data["hard_habits_protected"] >= 1
    assert inj_data["elastic_tasks_throttled"] >= 1

    # 10. Khóa mục tiêu, Sửa có kiểm soát (/revise) & Upload Bằng chứng
    lock_res = client.post(f"/goals/{year_goal_id}/lock", headers=headers)
    assert lock_res.status_code == 200

    revise_res = client.post(f"/goals/{year_goal_id}/revise", headers=headers, json={
        "reason": "Điều chỉnh mục tiêu sau khi đọc sách chuyên khảo 1000 trang",
        "new_target_value": 40
    })
    assert revise_res.status_code == 200

    first_task_id = today_tasks[0]["id"]
    blurry_file = ("blurry_photo.jpg", io.BytesIO(b"blurry_image_content_test_1234567890"), "image/jpeg")
    ev_blur = client.post(
        "/evidence/upload",
        headers=headers,
        data={"task_id": str(first_task_id), "evidence_type": "image"},
        files={"file": blurry_file}
    )
    assert ev_blur.status_code == 200
    ev_id = ev_blur.json()["data"]["evidence_id"]

    appeal_res = client.post(f"/evidence/{ev_id}/appeal", headers=headers, json={
        "appeal_note": "Đã hoàn thành buổi tập Gym đầy đủ."
    })
    assert appeal_res.status_code == 200
    assert appeal_res.json()["data"]["status"] == "accepted"


    # 11. Kiểm tra 3 mục Giao diện Web tương tác mới (Mục 1 Weighted Daily, Mục 2 GitHub Monthly Contributions, Mục 3 Chuỗi 4 bảng Ngày->Tuần->Tháng->Năm)
    contrib_res = client.get(f"/dashboard/contributions?year={date.today().year}&month={date.today().month}", headers=headers)
    assert contrib_res.status_code == 200
    c_data = contrib_res.json()["data"]
    assert "days" in c_data and len(c_data["days"]) >= 28
    assert "navigation" in c_data

    chain_res = client.get(f"/dashboard/timeframe-chain?target_date={today_str}", headers=headers)
    assert chain_res.status_code == 200
    chain_boxes = chain_res.json()["data"]["chain"]
    assert len(chain_boxes) == 4  # Ngày -> Tuần -> Tháng -> Năm

    web_res = client.get("/web")
    assert web_res.status_code == 200
    assert "DAILY TO-DO LIST" in web_res.text
