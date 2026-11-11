import requests
from datetime import date
from typing import Optional, Dict, Any, List

class APIClient:
    """Lớp giao tiếp REST API với chế độ Mock Data dành cho Streamlit UI."""
    def __init__(self, base_url: str = "http://localhost:8000", use_mock: bool = True):
        self.base_url = base_url
        self.use_mock = use_mock
        self.token: Optional[str] = None

    def set_token(self, token: str):
        self.token = token

    def _get_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    # --- HTTP HELPER (gọi REST API thật, bóc lớp {success, data, error}) ---
    def _request(self, method: str, path: str, **kwargs) -> Any:
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            res = requests.request(method, f"{self.base_url}{path}", headers=headers, timeout=30, **kwargs)
        except requests.RequestException as exc:
            raise Exception(f"Không kết nối được máy chủ tại {self.base_url}. Hãy chạy uvicorn app.main:app --port 8000.") from exc
        try:
            body = res.json()
        except ValueError:
            body = {}
        if res.status_code >= 400:
            detail = body.get("detail") or body.get("error") or f"Lỗi HTTP {res.status_code}"
            if isinstance(detail, list):
                detail = "; ".join(str(d.get("msg", d)) for d in detail)
            raise Exception(str(detail))
        if isinstance(body, dict) and "success" in body:
            if not body.get("success"):
                raise Exception(body.get("error") or "Yêu cầu thất bại")
            return body.get("data")
        return body

    # --- AUTHENTICATION & PROFILE ---
    def login(self, username: str, password: str) -> Dict[str, Any]:
        if self.use_mock:
            if username and password:
                self.token = "mock_jwt_token_dong_day1"
                return {
                    "access_token": self.token,
                    "token_type": "bearer",
                    "user": {"id": 1, "username": username, "email": f"{username}@example.com", "timezone": "Asia/Ho_Chi_Minh","onboarding_completed": False}
                }
            raise Exception("Tên đăng nhập hoặc mật khẩu không hợp lệ.")
        
        data = self._request("POST", "/auth/login", json={"email": username, "password": password})
        self.token = data.get("access_token")
        user = dict(data.get("user") or {})
        user.setdefault("username", user.get("full_name") or username)
        data["user"] = user
        return data
    # ➕ MỚI: URL mở luồng đăng nhập Google trên backend
    def google_login_url(self) -> str:
        """URL mở luồng đăng nhập Google trên backend (GET /auth/google/login)."""
        return f"{self.base_url}/auth/google/login"
    def register(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            return {"message": "Đăng ký tài khoản thành công!", "user_id": 1}
        payload = {
            "email": user_data["email"],
            "full_name": user_data.get("full_name") or user_data.get("username", ""),
            "password": user_data["password"],
        }
        self._request("POST", "/auth/register", json=payload)
        return {"message": "Đăng ký tài khoản thành công!"}


    def complete_onboarding(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Lưu khảo sát cá nhân hóa (POST /auth/onboarding). Trả về thông tin người dùng đã cập nhật."""
        if self.use_mock:
            return {
                "id": 1,
                "email": "mock@example.com",
                "full_name": "Người dùng mẫu",
                "occupation": payload.get("occupation"),
                "main_goal": payload.get("main_goal"),
                "interests": payload.get("interests", []),
                "health_status": payload.get("health_status"),
                "health_note": payload.get("health_note"),
                "onboarding_completed": True,
            }
        return self._request("POST", "/auth/onboarding", json=payload)

    def update_profile(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            return {"status": "success", "message": "Cập nhật hồ sơ thành công!"}
        return self._request("PUT", "/auth/me", json=profile_data)

    def get_telegram_link_code(self) -> str:
        if self.use_mock:
            return "TG-8899"
        data = self._request("POST", "/auth/telegram-link-code")
        return data.get("telegram_link_code", "TG-0000")

    # --- LIFE AUDIT & PILLARS ---
    def get_pillars(self) -> List[Dict[str, Any]]:
        if self.use_mock:
            return [
                {"id": 1, "name": "Sức khỏe", "description": "Rèn luyện thể chất, giấc ngủ và chế độ dinh dưỡng"},
                {"id": 2, "name": "Sự nghiệp & Tài chính", "description": "Phát triển công việc, kỹ năng chuyên môn và tài chính"},
                {"id": 3, "name": "Mối quan hệ", "description": "Gia đình, bạn bè và mạng lưới kết nối xã hội"},
                {"id": 4, "name": "Phát triển bản thân", "description": "Đọc sách, học tập kỹ năng mới và sở thích cá nhân"}
            ]
        return self._request("GET", "/pillars")

    def get_life_audit(self) -> Dict[str, Any]:
        if self.use_mock:
            return {
                "pillars": [
                    {"id": 1, "name": "Sức khỏe", "score": 7, "focus_type": "trọng tâm", "notes": "Cần tập thể dục đều đặn hơn"},
                    {"id": 2, "name": "Sự nghiệp & Tài chính", "score": 8, "focus_type": "phát triển", "notes": "Học thêm system architecture"},
                    {"id": 3, "name": "Mối quan hệ", "score": 6, "focus_type": "duy trì", "notes": "Dành thời gian cho gia đình"},
                    {"id": 4, "name": "Phát triển bản thân", "score": 8, "focus_type": "phát triển", "notes": "Đọc 24 cuốn sách/năm"}
                ],
                "summary": "Mục tiêu trọng tâm giai đoạn này là cải thiện sức khỏe và giữ vững đà phát triển sự nghiệp."
            }
        return {"pillars": self.get_pillars(), "summary": ""}

    def save_life_audit(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            return {"status": "success", "message": "Đã lưu Life Audit thành công!"}
        return self._request("POST", "/audit", json=audit_payload)

    # --- DASHBOARD & TASKS ---
    def get_today_tasks(self) -> List[Dict[str, Any]]:
        if self.use_mock:
            return [
                {
                    "id": 101, 
                    "title": "Chạy bộ 3km", 
                    "pillar": "Sức khỏe", 
                    "goal_parent": "Chạy 100km trong tháng 11", 
                    "status": "pending", 
                    "estimated_minutes": 30,
                    "evidence_required": True
                },
                {
                    "id": 102, 
                    "title": "Đọc 15 trang sách Thiết kế Hệ thống", 
                    "pillar": "Phát triển bản thân", 
                    "goal_parent": "Đọc 24 cuốn sách/năm", 
                    "status": "completed", 
                    "estimated_minutes": 45,
                    "evidence_required": False
                },
                {
                    "id": 103, 
                    "title": "Hoàn tất wireframe Streamlit UI", 
                    "pillar": "Sự nghiệp & Tài chính", 
                    "goal_parent": "Hoàn thành MVP AI Personal OS", 
                    "status": "in_progress", 
                    "estimated_minutes": 120,
                    "evidence_required": False
                }
            ]
        raw = self._request("GET", "/tasks/today") or []
        tasks = []
        for t in raw:
            goal_nodes = [n for n in t.get("lineage", []) if str(n.get("type", "")).startswith("goal_")]
            nearest_goal = goal_nodes[-1]["title"] if goal_nodes else "Chưa liên kết mục tiêu"
            tasks.append({
                "id": t["id"],
                "title": t["title"],
                "pillar": t.get("catalog_name", "Chưa phân loại"),
                "goal_parent": nearest_goal,
                "status": t.get("status", "pending"),
                "estimated_minutes": t.get("estimated_minutes", 0),
                "evidence_required": bool(t.get("requires_evidence")),
                "target_value": t.get("target_value", 1.0),
                "is_hard_habit": bool(t.get("is_hard_habit")),
            })
        return tasks
    # --- MONTHLY TRACKER & GOAL HIERARCHY ---
    def get_monthly_tracker_data(self) -> Dict[str, Any]:
        if self.use_mock:
            # Dữ liệu 30 ngày giả lập với % hoàn thành ngẫu nhiên/chuẩn bị sẵn
            days_data = [
                {"day": i, "completion_rate": rate}
                for i, rate in enumerate([
                    80, 100, 60, 40, 90, 100, 20, 0, 75, 85,
                    100, 90, 50, 30, 70, 80, 100, 95, 60, 40,
                    100, 85, 90, 70, 50, 100, 90, 80, 60, 75
                ], start=1)
            ]
            avg_rate = sum(d["completion_rate"] for d in days_data) / len(days_data)
            return {"days": days_data, "monthly_average": avg_rate}
        
        data = self._request("GET", "/dashboard/contributions") or {}
        days = [{"day": d["day"], "completion_rate": d["completion_percent"]} for d in data.get("days", [])]
        avg = sum(d["completion_rate"] for d in days) / len(days) if days else 0.0
        return {"days": days, "monthly_average": avg}

    def get_goal_hierarchy_data(self) -> Dict[str, Any]:
        if self.use_mock:
            return {
                "day_tasks": [
                    {"id": 1, "title": "Chạy bộ 3km", "completed": True},
                    {"id": 2, "title": "Đọc 15 trang sách Thiết kế Hệ thống", "completed": True},
                    {"id": 3, "title": "Hoàn thiện 2 tab UI Streamlit", "completed": False},
                    {"id": 4, "title": "Uống đủ 2L nước", "completed": False}
                ],
                "week_tasks": [
                    {"id": 101, "title": "Hoàn thành 100% UI/UX Streamlit Ngày 1-6", "progress": 0.75},
                    {"id": 102, "title": "Đọc xong 1 cuốn sách Kiến trúc Phần mềm", "progress": 0.50},
                    {"id": 103, "title": "Tập thể dục 5 buổi/tuần", "progress": 0.80}
                ],
                "month_tasks": [
                    {"id": 201, "title": "Nghiệm thu MVP Phase 1 (Life Audit + AI Planner)", "progress": 0.60},
                    {"id": 202, "title": "Chạy tổng cộng 80km trong tháng", "progress": 0.45},
                    {"id": 203, "title": "Hoàn thành 4 bài kiểm thử tích hợp", "progress": 0.30}
                ],
                "year_goals": [
                    {"id": 301, "title": "Xây dựng thành công AI Personal Operating System", "progress": 0.35},
                    {"id": 302, "title": "Đọc 24 cuốn sách phát triển bản thân", "progress": 0.40},
                    {"id": 303, "title": "Chạy bộ 1.000 km", "progress": 0.25}
                ]
            }
        
        trees = self._request("GET", "/goals/tree") or []
        today = date.today().isoformat()
        out = {"day_tasks": [], "week_tasks": [], "month_tasks": [], "year_goals": []}
        bucket = {"year": "year_goals", "month": "month_tasks", "week": "week_tasks"}

        def walk(node: Dict[str, Any]) -> None:
            key = bucket.get(node.get("level"))
            if key:
                out[key].append({
                    "id": node["id"],
                    "title": node["title"],
                    "progress": float(node.get("progress_percent", 0)) / 100.0,
                })
            for t in node.get("tasks", []):
                if t.get("due_date") == today:
                    out["day_tasks"].append({
                        "id": t["id"],
                        "title": t["title"],
                        "completed": t.get("status") == "completed",
                    })
            for child in node.get("children", []):
                walk(child)

        for tree in trees:
            walk(tree)
        return out
    # --- PROFILE ---
    def get_profile(self) -> Dict[str, Any]:
        """Lấy hồ sơ hiện tại (GET /auth/me)."""
        if self.use_mock:
            return {
                "full_name": "Người dùng mẫu",
                "timezone": "Asia/Ho_Chi_Minh",
                "free_hours_per_day": 3.0,
                "rest_days": [6],
                "telegram_chat_id": None,
            }
        return self._request("GET", "/auth/me")
        # --- GOALS ---
    

    def lock_goal(self, goal_id: int) -> Dict[str, Any]:
        """Khóa kế hoạch và lưu bản gốc vào Plan_Revisions (POST /goals/{id}/lock)."""
        if self.use_mock:
            return {"goal_id": goal_id, "is_locked": True, "version": 1, "message": "Đã khóa (giả lập)."}
        return self._request("POST", f"/goals/{goal_id}/lock")
    # --- EVIDENCE UPLOAD ---
    def upload_evidence(self, task_id: int, file) -> Dict[str, Any]:
        """Tải ảnh minh chứng thực thi nhiệm vụ lên hệ thống."""
        if self.use_mock:
            return {
                "evidence_id": 9001,
                "status": "success",
                "message": f"Đã nhận minh chứng cho nhiệm vụ #{task_id}!",
                "ai_extracted": "Ảnh hợp lệ (Ví dụ: Đã xác minh hoàn thành)",
                "confidence": 0.95
            }
        files = {"file": (file.name, file.getvalue(), file.type)}
        data = self._request(
            "POST", "/evidence/upload",
            data={"task_id": task_id, "evidence_type": "image"},
            files=files,
        )
        status = data.get("status", "pending")
        return {
            "evidence_id": data.get("evidence_id"),
            "status": status,
            "message": f"Đã nhận minh chứng · trạng thái: {status}",
            "ai_extracted": data.get("extracted_data"),
            "confidence": data.get("ai_confidence", 0.0),
        }    
    # --- COMPLETE TASK ---
    def complete_task(self, task_id: int, target_value: float = 1.0) -> Dict[str, Any]:
        """Đánh dấu một nhiệm vụ đã hoàn thành (POST /tasks/{id}/progress)."""
        if self.use_mock:
            return {"status": "completed"}
        return self._request(
            "POST", f"/tasks/{task_id}/progress",
            json={"completed_value": target_value, "status": "completed"},
        )
        # --- AI PLANNER (draft → sửa → xác nhận) ---
    def planner_draft(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Sinh bản nháp mục tiêu bằng AI, chưa ghi DB (POST /planner/draft)."""
        if self.use_mock:
            text = payload.get("raw_goal_statement", "").strip()
            answers = payload.get("user_answers") or {}
            needs_q = not answers and len(text) < 25
            draft = {
                "goal_type": "measurable",
                "suggested_title": text[:120] or "Mục tiêu mới",
                "target_value": 48.0,
                "unit": "quyển",
                "frequency_per_week": 1,
                "is_hard_habit": bool(payload.get("is_hard_habit")),
                "daily_throughput_limit": payload.get("daily_throughput_limit"),
                "needs_clarification": needs_q,
                "clarifying_questions": (
                    ["Bạn có thể dành bao nhiêu phút mỗi ngày cho việc này?"] if needs_q else []
                ),
                "assumptions": ["Mỗi quyển trung bình khoảng 300 trang", "Làm việc 5 ngày mỗi tuần"],
                "uncertainties": ["Chưa biết mức độ ưu tiên thực tế trong tháng cao điểm"],
                "milestones": [
                    {"title": "Hoàn thành 4 quyển đầu tiên", "order_index": 1,
                     "estimated_hours": 20.0, "depends_on_order": None, "deadline_offset_days": 30},
                    {"title": "Hoàn thành 8 quyển", "order_index": 2,
                     "estimated_hours": 40.0, "depends_on_order": 1, "deadline_offset_days": 60},
                ],
                "monthly_targets": [], "weekly_targets": [], "daily_sample_tasks": [],
            }
            capacity = {
                "is_overloaded": False, "free_hours_per_day": 3.0, "daily_limit_minutes": 180,
                "overloaded_days_count": 0, "overloaded_days": [],
                "recommendations": [],
            }
            return {"engine_used": "mock", "draft": draft, "capacity_warning": capacity}
        return self._request("POST", "/planner/draft", json=payload)

    def planner_confirm(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Người dùng đã duyệt bản nháp → lưu vào DB (POST /planner/confirm)."""
        if self.use_mock:
            return {
                "message": "Đã lưu kế hoạch chính thức vào hệ thống.",
                "plan_summary": {"year_goal_id": 1},
            }
        return self._request("POST", "/planner/confirm", json=payload)

    # --- REVISE LOCKED GOAL & PLAN HISTORY ---
    def revise_goal(self, goal_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Sửa mục tiêu đã khóa có lý do, lưu lịch sử (POST /goals/{id}/revise)."""
        if self.use_mock:
            return {"goal_id": goal_id, "version": 2, "message": "Đã cập nhật (giả lập)."}
        return self._request("POST", f"/goals/{goal_id}/revise", json=payload)

    def get_goal_revisions(self, goal_id: int) -> List[Dict[str, Any]]:
        """Lịch sử phiên bản của một mục tiêu (GET /goals/{id}/revisions)."""
        if self.use_mock:
            return [
                {"version": 1, "reason": "Kế hoạch ban đầu", "title": "Đọc 48 quyển sách trong năm",
                 "confirmed_at": "2026-01-05T08:00:00"},
            ]
        return self._request("GET", f"/goals/{goal_id}/revisions") or []

    # --- EVIDENCE APPEAL ---
    def appeal_evidence(self, evidence_id: int, appeal_note: str,
                        override_value: Optional[float] = None) -> Dict[str, Any]:
        """Khiếu nại / bổ sung giải thích cho bằng chứng (POST /evidence/{id}/appeal)."""
        if self.use_mock:
            return {"evidence_id": evidence_id, "status": "accepted", "appeal_flag": True,
                    "message": "Đã ghi nhận khiếu nại (giả lập)."}
        body: Dict[str, Any] = {"appeal_note": appeal_note}
        if override_value is not None:
            body["override_value"] = override_value
        return self._request("POST", f"/evidence/{evidence_id}/appeal", json=body)
    def google_login_url(self) -> str:
        """URL backend để bắt đầu đăng nhập Google."""
        if self.use_mock:
            return "#"
        return f"{self.base_url}/auth/google/login"

    def login_with_token(self, token: str) -> Dict[str, Any]:
        """Dùng JWT nhận từ Google để lấy thông tin người dùng."""
        if self.use_mock:
            self.token = "mock_google_token"
            return {"id": 1, "email": "google.user@example.com", "full_name": "Google User","onboarding_completed": False}
        self.token = token
        return self._request("GET", "/auth/me")
    
    # --- GOAL CREATE / EDIT / TREE (Đồng: Ngày 7–9) ---
    def get_goal_trees(self) -> List[Dict[str, Any]]:
        """Cây mục tiêu đầy đủ năm → tháng → tuần → ngày (GET /goals/tree)."""
        if self.use_mock:
            today = date.today().isoformat()
            return [{
                "id": 301, "title": "Đọc 24 cuốn sách phát triển bản thân", "level": "year",
                "goal_type": "measurable", "target_value": 24, "current_value": 8, "unit": "quyển",
                "progress_percent": 33.3, "is_locked": True, "version": 1, "deadline": "2026-12-31",
                "tasks": [],
                "children": [{
                    "id": 302, "title": "Đọc 2 cuốn mỗi tháng", "level": "month",
                    "goal_type": "measurable", "target_value": 2, "current_value": 1, "unit": "quyển",
                    "progress_percent": 50.0, "is_locked": True, "version": 1, "deadline": "2026-11-30",
                    "tasks": [{"id": 1, "title": "Đọc 15 trang Thiết kế Hệ thống", "due_date": today,
                               "status": "pending", "target_value": 15, "completed_value": 0, "unit": "trang"}],
                    "children": [],
                }],
            }]
        return self._request("GET", "/goals/tree") or []

    def create_goal(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Tạo mục tiêu thủ công, backend tự phân rã (POST /goals). Chưa khóa."""
        if self.use_mock:
            return {"year_goal_id": 999, "title": payload.get("title", "")}
        return self._request("POST", "/goals", json=payload)

    def update_goal(self, goal_id: int, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Sửa mục tiêu CHƯA khóa (PUT /goals/{id}). Backend yêu cầu đủ trường của GoalCreateRequest."""
        if self.use_mock:
            return {"goal_id": goal_id, "title": payload.get("title", "")}
        return self._request("PUT", f"/goals/{goal_id}", json=payload)

    # --- WEEKLY REVIEW (Đồng: Ngày 18–19) ---
    def get_weekly_review_ai(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Nhận xét tuần do AI/quy tắc sinh ra (POST /planner/weekly-review-ai)."""
        if self.use_mock:
            return {
                "summary": "Tuần này bạn hoàn thành khoảng 60% nhiệm vụ đã lên kế hoạch.",
                "insights": ["Thói quen buổi sáng được giữ đều đặn.", "Một số nhiệm vụ đọc sách bị trễ."],
                "next_week_suggestions": ["Giữ nguyên Hard Habit.", "Giảm bớt khối lượng đọc vào ngày bận."],
                "engine": "mock",
            }
        return self._request("POST", "/planner/weekly-review-ai", json=metrics)
