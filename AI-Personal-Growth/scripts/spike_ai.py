import time
from datetime import date, timedelta
from app.models import User, Task
from app.schemas import PlannerDraftRequest
from app.services.planner import generate_ai_plan_draft
from app.services.vision import analyze_evidence_with_ai

def run_spike():
    print("=== SPIKE AI: PLANNER & VISION ===")
    mock_user = User(id=1, email="bach@example.com", full_name="Bách", hashed_password="x", free_hours_per_day=3.0)

    t0 = time.perf_counter()
    req = PlannerDraftRequest(
        pillar_id=2,
        raw_goal_statement="Đọc 48 quyển sách chuyên ngành AI trong năm nay",
        start_date=date.today(),
        deadline=date.today() + timedelta(days=365)
    )
    draft, engine = generate_ai_plan_draft(req, mock_user)
    t1 = time.perf_counter()
    print(f"[1] AI Planner ({engine}) - Latency: {(t1 - t0)*1000:.1f} ms")
    print("    Phân loại:", draft.goal_type, "| Target:", draft.target_value, draft.unit)
    print("    Giả định:", draft.assumptions)

    t2 = time.perf_counter()
    mock_task = Task(id=1, user_id=1, goal_id=1, title="Đọc 45 trang sách Clean Architecture", target_value=45.0, unit="trang")
    vision_res = analyze_evidence_with_ai(
        task=mock_task,
        evidence_type="image",
        file_bytes=b"fake_clear_book_page_image_bytes_for_spike_testing_1234567890",
        mime_type="image/jpeg",
        text_or_url=None,
        filename="page_45_clear.jpg"
    )
    t3 = time.perf_counter()
    print(f"[2] AI Vision - Latency: {(t3 - t2)*1000:.1f} ms")
    print("    Confidence:", vision_res.ai_confidence, "| Extracted:", vision_res.extracted_data)

if __name__ == "__main__":
    run_spike()
