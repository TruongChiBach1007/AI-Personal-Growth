import os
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
        timeout = kwargs.pop("timeout", 75)
        try:
            res = requests.request(method, f"{self.base_url}{path}", headers=headers, timeout=timeout, **kwargs)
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
        public_url = os.getenv("PUBLIC_URL", "").strip().rstrip("/")
        if public_url:
            return f"{public_url}/auth/google/login"
        if os.getenv("USE_RELATIVE_AUTH", "").lower() in ("1", "true", "yes"):
            return "/auth/google/login"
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

    def get_latest_life_audit(self) -> Dict[str, Any]:
        if self.use_mock:
            return {
                "has_completed_audit": True,
                "free_hours_per_day": 3.0,
                "daily_limit_minutes": 180,
                "pillar_budgets": [
                    {"pillar_id": 1, "pillar_code": "health", "pillar_name": "Sức khỏe", "score": 7, "priority_group": "focus", "current_state": "Đang vận động cơ bản", "gap": "Giảm mỡ, tăng cơ săn chắc", "share_percent": 45.0, "recommended_daily_minutes": 80},
                    {"pillar_id": 4, "pillar_code": "intellect", "pillar_name": "Phát triển bản thân", "score": 6, "priority_group": "develop", "current_state": "Vẫn học đều nhưng dễ mất tập trung", "gap": "Đạt Học bổng KKHT", "share_percent": 30.0, "recommended_daily_minutes": 55},
                    {"pillar_id": 2, "pillar_code": "finance", "pillar_name": "Sự nghiệp & Tài chính", "score": 6, "priority_group": "maintain", "current_state": "Đang đi học", "gap": "Hoàn thiện dự án thực tế", "share_percent": 13.0, "recommended_daily_minutes": 23},
                    {"pillar_id": 3, "pillar_code": "family", "pillar_name": "Mối quan hệ", "score": 8, "priority_group": "maintain", "current_state": "Gia đình êm ấm", "gap": "Gọi điện hỏi thăm đều đặn", "share_percent": 12.0, "recommended_daily_minutes": 22},
                ],
            }
        return self._request("GET", "/audit/latest") or {}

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
        out = {"day_tasks": [], "week_tasks": [], "month_tasks": [], "year_goals": [], "raw_trees": trees}
        bucket = {"year": "year_goals", "sprint": "year_goals", "month": "month_tasks", "week": "week_tasks"}

        def walk(node: Dict[str, Any], root_title: str = "") -> None:
            cur_root = root_title or node.get("title", "")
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
                        "target_value": float(t.get("target_value") or 1.0),
                        "estimated_minutes": int(t.get("estimated_minutes") or 45),
                        "goal_parent": cur_root,
                    })
            for child in node.get("children", []):
                walk(child, cur_root)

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
    # --- EVIDENCE UPLOAD (Ảnh AI Vision, Link kết quả hoặc Nhật ký thu hoạch) ---
    def upload_evidence(
        self,
        task_id,
        file=None,
        evidence_type: str = "image",
        text_or_url: Optional[str] = None,
        task_title: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Nộp minh chứng thực thi nhiệm vụ (Ảnh chụp, Tài liệu, Link hoặc Ghi chú thu hoạch)."""
        if self.use_mock:
            return {
                "evidence_id": 9001,
                "status": "accepted",
                "message": f"Đã xác thực minh chứng cho nhiệm vụ #{task_id}!",
                "ai_extracted": {"summary": text_or_url or "Ảnh minh chứng hợp lệ"},
                "reasoning": "Nội dung minh chứng khớp rõ ràng với yêu cầu nhiệm vụ.",
                "confidence": 0.95,
            }
        form_data: Dict[str, Any] = {"task_id": str(task_id), "evidence_type": evidence_type}
        if text_or_url:
            form_data["text_or_url"] = text_or_url
        if task_title:
            form_data["task_title"] = str(task_title)
        files = {"file": (file.name, file.getvalue(), file.type)} if file is not None else None
        data = self._request(
            "POST",
            "/evidence/upload",
            data=form_data,
            files=files,
        )
        status = data.get("status", "pending")
        return {
            "evidence_id": data.get("evidence_id"),
            "status": status,
            "message": f"Đã kiểm tra minh chứng · trạng thái: {status}",
            "ai_extracted": data.get("extracted_data"),
            "reasoning": data.get("reasoning", ""),
            "confidence": data.get("ai_confidence", 0.0),
        }

    def delete_goal(self, goal_id: int) -> Dict[str, Any]:
        """Xóa một mục tiêu cùng các mục tiêu con và nhiệm vụ ngày (DELETE /goals/{id})."""
        if self.use_mock:
            return {"deleted_goal_id": goal_id}
        return self._request("DELETE", f"/goals/{goal_id}")    
    # --- COMPLETE TASK ---
    def complete_task(self, task_id: int, target_value: float = 1.0) -> Dict[str, Any]:
        """Đánh dấu một nhiệm vụ đã hoàn thành (POST /tasks/{id}/progress)."""
        if self.use_mock:
            return {"status": "completed"}
        return self._request(
            "POST", f"/tasks/{task_id}/progress",
            json={"completed_value": target_value, "status": "completed"},
        )

    def uncomplete_task(self, task_id: int) -> Dict[str, Any]:
        """Chuyển nhiệm vụ từ đã hoàn thành về chưa hoàn thành (POST /tasks/{id}/progress)."""
        if self.use_mock:
            return {"status": "pending"}
        return self._request(
            "POST", f"/tasks/{task_id}/progress",
            json={"completed_value": 0.0, "status": "pending"},
        )

    def get_monthly_workload_health(self, lookback_days: int = 30) -> Dict[str, Any]:
        """Kiểm tra tỷ lệ miss 30 ngày gần nhất (GET /planner/monthly-health)."""
        if self.use_mock:
            return {
                "triggered": False,
                "severity": "ok",
                "missed_count": 0,
                "total_evaluated": 0,
                "miss_rate_percent": 0.0,
                "reduction_percent": 0,
                "adjusted_tasks_count": 0,
                "protected_hard_habits_count": 0,
                "saved_minutes_total": 0,
                "summary_message": "Chế độ dữ liệu mẫu.",
                "adjusted_preview": [],
            }
        return self._request("GET", f"/planner/monthly-health?lookback_days={lookback_days}")

    def trigger_monthly_auto_adjust(self, lookback_days: int = 30, force: bool = False) -> Dict[str, Any]:
        """Kích hoạt AI tự động giảm tải nhiệm vụ mềm sắp tới (POST /planner/auto-adjust-monthly)."""
        if self.use_mock:
            return {
                "triggered": True,
                "reduction_percent": 25,
                "adjusted_tasks_count": 3,
                "protected_hard_habits_count": 1,
                "saved_minutes_total": 45,
                "summary_message": "AI đã tự động giảm 25% khối lượng cho 3 nhiệm vụ mềm sắp tới.",
                "adjusted_preview": [],
            }
        return self._request(
            "POST",
            f"/planner/auto-adjust-monthly?lookback_days={lookback_days}&force={'true' if force else 'false'}",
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
        public_url = os.getenv("PUBLIC_URL", "").strip().rstrip("/")
        if public_url:
            return f"{public_url}/auth/google/login"
        if os.getenv("USE_RELATIVE_AUTH", "").lower() in ("1", "true", "yes"):
            return "/auth/google/login"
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

    # --- AI PILLAR EXPERT & NOTEBOOKLM SOURCES ---
    def _ensure_mock_expert_store(self) -> None:
        if not hasattr(self, "_mock_sources"):
            self._mock_sources: List[Dict[str, Any]] = []
            self._mock_sessions: Dict[int, Dict[str, Any]] = {}
            self._mock_next_id = 500

    def get_expert_personas(self) -> List[Dict[str, Any]]:
        """Lấy danh sách Chuyên gia AI tương ứng với 4 trụ cột + hồ sơ cá nhân hóa."""
        if self.use_mock:
            self._ensure_mock_expert_store()
            base_snap = {
                "full_name": "Người dùng mẫu",
                "occupation": "Kỹ sư phần mềm / Sinh viên CNTT",
                "main_goal": "Phát triển toàn diện 4 trụ cột",
                "interests": ["Đọc sách", "Thể thao / Chạy bộ"],
                "health_summary": "Khỏe mạnh, thể lực tốt",
                "free_hours_per_day": 3.0,
                "daily_limit_minutes": 180,
                "rest_days_labels": ["Chủ nhật"],
                "audit_score": 7,
                "currently_overloaded_days": 0,
            }
            return [
                {
                    "pillar_id": 1,
                    "pillar_code": "health",
                    "pillar_name": "Sức khỏe",
                    "pillar_description": "Rèn luyện thể chất, giấc ngủ và chế độ dinh dưỡng",
                    "expert_title": "HLV Thể hình, Dinh dưỡng & Giấc ngủ Cá nhân",
                    "expert_role_badge": "Pro PT & Holistic Health Coach",
                    "icon": "🏋️",
                    "accent_bg": "#eefaf5",
                    "accent_color": "#14795f",
                    "tagline": "Thiết kế lịch tập, dinh dưỡng và phục hồi sát với thể trạng và quỹ giờ bận rộn của bạn.",
                    "starter_prompts": [
                        "Tư vấn giúp mình lộ trình giảm mỡ tăng cơ bền vững phù hợp lịch rảnh",
                        "Phân tích giáo án từ tài liệu / link YouTube đính kèm và cá nhân hóa cho mình",
                        "Thiết lập thói quen vận động & ngủ sớm cho người hay ngồi máy tính nhiều",
                    ],
                    "quick_replies": [
                        "Mình tập tại phòng Gym, mới tập lại, rảnh 45-60 phút/buổi",
                        "Mình muốn tập tại nhà không cần dụng cụ, 30 phút/ngày",
                        "Ưu tiên giảm mỡ + ngủ trước 23h, không có chấn thương",
                    ],
                    "active_sources_count": len([s for s in self._mock_sources if s["pillar_id"] == 1 and s["is_active"]]),
                    "user_snapshot": base_snap,
                },
                {
                    "pillar_id": 2,
                    "pillar_code": "finance",
                    "pillar_name": "Sự nghiệp & Tài chính",
                    "pillar_description": "Phát triển công việc, kỹ năng chuyên môn và tài chính",
                    "expert_title": "Cố vấn Chiến lược Sự nghiệp & Tài chính Cá nhân",
                    "expert_role_badge": "Senior Career & Personal Finance Strategist",
                    "icon": "💼",
                    "accent_bg": "#fff7e8",
                    "accent_color": "#9a6715",
                    "tagline": "Hoạch định lộ trình thăng tiến nghề nghiệp, nâng cấp kỹ năng tạo thu nhập và quản trị dòng tiền.",
                    "starter_prompts": [
                        "Xây dựng lộ trình nâng cấp kỹ năng nghề nghiệp & Portfolio trong 90 ngày",
                        "Lập kế hoạch tiết kiệm và quản lý tài chính cá nhân thực tế hàng tháng",
                        "Biến nội dung tài liệu / video sự nghiệp đính kèm thành kế hoạch hành động",
                    ],
                    "quick_replies": [
                        "Mình muốn hoàn thiện dự án thực tế & CV để ứng tuyển trong 3 tháng",
                        "Mình có thể dành 60-90 phút Deep Work mỗi tối các ngày trong tuần",
                    ],
                    "active_sources_count": len([s for s in self._mock_sources if s["pillar_id"] == 2 and s["is_active"]]),
                    "user_snapshot": base_snap,
                },
                {
                    "pillar_id": 3,
                    "pillar_code": "family",
                    "pillar_name": "Mối quan hệ",
                    "pillar_description": "Gia đình, bạn bè và mạng lưới kết nối xã hội",
                    "expert_title": "Chuyên gia Tâm lý Giao tiếp & Cân bằng Cuộc sống",
                    "expert_role_badge": "Relationship & Life Balance Coach",
                    "icon": "🤝",
                    "accent_bg": "#fdf0f5",
                    "accent_color": "#a8386b",
                    "tagline": "Nuôi dưỡng kết nối gia đình ấm áp, nâng cao chất lượng giao tiếp và giữ cân bằng cảm xúc.",
                    "starter_prompts": [
                        "Gợi ý thói quen gắn kết gia đình ấm áp khi lịch học/làm việc bận rộn",
                        "Rèn luyện kỹ năng giao tiếp lắng nghe sâu và mở rộng kết nối chất lượng",
                    ],
                    "quick_replies": [
                        "Mình muốn dành thời gian chất lượng không điện thoại mỗi tối / cuối tuần",
                        "Duy trì gọi điện hỏi thăm & về thăm gia đình đều đặn hàng tuần",
                    ],
                    "active_sources_count": len([s for s in self._mock_sources if s["pillar_id"] == 3 and s["is_active"]]),
                    "user_snapshot": base_snap,
                },
                {
                    "pillar_id": 4,
                    "pillar_code": "intellect",
                    "pillar_name": "Phát triển bản thân",
                    "pillar_description": "Đọc sách, học tập kỹ năng mới và sở thích cá nhân",
                    "expert_title": "Chuyên gia Khoa học Học tập & Cố vấn Tri thức",
                    "expert_role_badge": "Learning Scientist & Academic Mentor",
                    "icon": "📚",
                    "accent_bg": "#f0edff",
                    "accent_color": "#5b42c8",
                    "tagline": "Ứng dụng Active Recall, Spaced Repetition và Deep Work để biến sách vở thành năng lực thực sự.",
                    "starter_prompts": [
                        "Thiết kế lộ trình tự học kỹ năng mới / ngoại ngữ hiệu quả, không bỏ cuộc",
                        "Chia nhỏ giáo trình PDF hoặc bài giảng YouTube thành lịch học hàng ngày",
                    ],
                    "quick_replies": [
                        "Mình đọc được 25-40 trang sách/ngày và muốn ghi nhớ sâu để áp dụng",
                        "Kết hợp 50% học lý thuyết và 50% làm bài tập / thực hành thực tế",
                    ],
                    "active_sources_count": len([s for s in self._mock_sources if s["pillar_id"] == 4 and s["is_active"]]),
                    "user_snapshot": base_snap,
                },
            ]
        return self._request("GET", "/expert/personas") or []

    def get_knowledge_sources(self, pillar_id: Optional[int] = None) -> List[Dict[str, Any]]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            if pillar_id is None:
                return list(self._mock_sources)
            return [s for s in self._mock_sources if s["pillar_id"] == pillar_id]
        params = {"pillar_id": pillar_id} if pillar_id is not None else None
        return self._request("GET", "/expert/sources", params=params) or []

    def upload_knowledge_file(self, pillar_id: int, uploaded_file) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            self._mock_next_id += 1
            ext = (uploaded_file.name.rsplit(".", 1)[-1].lower() if "." in uploaded_file.name else "pdf")
            src = {
                "id": self._mock_next_id,
                "pillar_id": pillar_id,
                "source_type": ext if ext in {"pdf", "docx"} else "text",
                "title": uploaded_file.name,
                "source_url_or_name": uploaded_file.name,
                "summary": f"Đã trích xuất nội dung trọng tâm từ tệp '{uploaded_file.name}' (Chế độ giả lập).",
                "key_points": ["Nguyên lý cốt lõi từ tài liệu", "Tần suất khuyến nghị có thể tùy biến theo giờ rảnh"],
                "word_count": 850,
                "is_active": True,
            }
            self._mock_sources.insert(0, src)
            return src
        files = {"file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type or "application/octet-stream")}
        return self._request("POST", "/expert/sources/upload", data={"pillar_id": pillar_id}, files=files)

    def add_knowledge_link(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            self._mock_next_id += 1
            url_str = payload.get("url_or_title", "Tài liệu tham khảo")
            stype = "youtube" if ("youtube" in url_str.lower() or "youtu.be" in url_str.lower()) else payload.get("source_type", "web")
            src = {
                "id": self._mock_next_id,
                "pillar_id": payload["pillar_id"],
                "source_type": stype,
                "title": f"{'Video YouTube' if stype == 'youtube' else 'Nguồn tham khảo'}: {url_str[:65]}",
                "source_url_or_name": url_str,
                "summary": "Tài liệu cung cấp phương pháp thực hành bài bản, có thể điều chỉnh cường độ cho lịch cá nhân 3 giờ/ngày.",
                "key_points": ["Chia lộ trình theo từng giai đoạn tăng dần", "Ưu tiên tính đều đặn hơn cường độ quá sức"],
                "word_count": 1240,
                "is_active": True,
            }
            self._mock_sources.insert(0, src)
            return src
        return self._request("POST", "/expert/sources/link", json=payload)

    def toggle_knowledge_source(self, source_id: int, is_active: bool) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            for s in self._mock_sources:
                if s["id"] == source_id:
                    s["is_active"] = is_active
                    return s
            return {"id": source_id, "is_active": is_active}
        return self._request("PATCH", f"/expert/sources/{source_id}/toggle", json={"is_active": is_active})

    def delete_knowledge_source(self, source_id: int) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            self._mock_sources = [s for s in self._mock_sources if s["id"] != source_id]
            return {"deleted_id": source_id}
        return self._request("DELETE", f"/expert/sources/{source_id}")

    def get_expert_sessions(self, pillar_id: Optional[int] = None) -> List[Dict[str, Any]]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            vals = list(self._mock_sessions.values())
            if pillar_id is not None:
                vals = [v for v in vals if v["pillar_id"] == pillar_id]
            return [{"id": v["session_id"], "pillar_id": v["pillar_id"], "title": v["title"], "has_draft": bool(v.get("latest_draft"))} for v in reversed(vals)]
        params = {"pillar_id": pillar_id} if pillar_id is not None else None
        return self._request("GET", "/expert/sessions", params=params) or []

    def create_expert_session(self, pillar_id: int, title: Optional[str] = None) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            self._mock_next_id += 1
            sid = self._mock_next_id
            personas = {p["pillar_id"]: p for p in self.get_expert_personas()}
            p_info = personas.get(pillar_id, {"expert_title": "Chuyên gia Cố vấn AI", "pillar_name": "Trụ cột", "icon": "✨", "starter_prompts": []})
            welcome = (
                f"Chào bạn! Mình là **{p_info['expert_title']}** {p_info['icon']}.\n\n"
                f"Mình đã nắm quỹ giờ rảnh **3.0 giờ/ngày** (nghỉ Chủ nhật) từ hồ sơ của bạn. "
                f"Hãy chia sẻ mục tiêu bạn muốn đạt được (hoặc đính kèm link YouTube / PDF bên trái), "
                f"mình sẽ hỏi nhanh vài điểm quan trọng để cá nhân hóa lộ trình chi tiết cho bạn nhé!"
            )
            sess = {
                "session_id": sid,
                "pillar_id": pillar_id,
                "title": title or f"Tư vấn {p_info['pillar_name']}",
                "extracted_context": {},
                "latest_draft": None,
                "capacity_warning": None,
                "messages": [{
                    "id": 1,
                    "role": "assistant",
                    "content": welcome,
                    "citations": [],
                    "follow_up_questions": [],
                    "quick_replies": p_info.get("starter_prompts", [])[:3],
                    "readiness_score": 15,
                    "discovery_stage": "discovering",
                }],
            }
            self._mock_sessions[sid] = sess
            return sess
        body: Dict[str, Any] = {"pillar_id": pillar_id}
        if title:
            body["title"] = title
        return self._request("POST", "/expert/sessions", json=body)

    def get_expert_session_detail(self, session_id: int) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            return self._mock_sessions.get(session_id) or self.create_expert_session(1)
        return self._request("GET", f"/expert/sessions/{session_id}")

    def delete_expert_session(self, session_id: int) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            self._mock_sessions.pop(session_id, None)
            return {"deleted_session_id": session_id}
        return self._request("DELETE", f"/expert/sessions/{session_id}")

    def send_expert_chat(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            self._ensure_mock_expert_store()
            sid = payload.get("session_id")
            pillar_id = payload["pillar_id"]
            sess = self._mock_sessions.get(sid) if sid else None
            if not sess:
                sess = self.create_expert_session(pillar_id)
                sid = sess["session_id"]
            msg_text = payload.get("message", "")
            sess["messages"].append({"id": len(sess["messages"]) + 1, "role": "user", "content": msg_text, "citations": []})
            user_turns = len([m for m in sess["messages"] if m["role"] == "user"])
            active_srcs = [s for s in self._mock_sources if s["pillar_id"] == pillar_id and s["is_active"]]
            citations = [{"source_title": active_srcs[0]["title"], "locator": "Mục 1 · Nguyên lý chính", "snippet": active_srcs[0]["summary"]}] if active_srcs else []

            if not payload.get("force_generate_plan") and user_turns < 2:
                sess["extracted_context"]["Mục tiêu trọng tâm"] = msg_text[:90]
                reply = (
                    "Rất rõ ràng! Để mình thiết kế lịch trình cá nhân hóa vừa khít với nhịp sinh hoạt của bạn, "
                    "bạn cho mình biết thêm nhanh **2 thông tin** này nhé:\n\n"
                    "1. **Điểm xuất phát & môi trường thực hiện** hiện tại của bạn như thế nào?\n"
                    "2. **Số buổi mỗi tuần & khung giờ trong ngày** bạn thấy thoải mái nhất để duy trì lâu dài?"
                )
                ai_msg = {
                    "id": len(sess["messages"]) + 1,
                    "role": "assistant",
                    "content": reply,
                    "citations": citations,
                    "follow_up_questions": ["Điểm xuất phát hiện tại?", "Số buổi/tuần thuận tiện nhất?"],
                    "quick_replies": ["Mình ở mức cơ bản, dành được 4 buổi/tuần (45 phút/buổi)", "Mình muốn duy trì đều đặn 5 buổi/tuần vào buổi tối"],
                    "readiness_score": 55,
                    "discovery_stage": "discovering",
                }
                sess["messages"].append(ai_msg)
                return {
                    "session_id": sid,
                    "pillar_id": pillar_id,
                    "engine_used": "mock_expert",
                    "message": ai_msg,
                    "extracted_context": sess["extracted_context"],
                    "proposed_plan": sess.get("latest_draft"),
                    "capacity_warning": sess.get("capacity_warning"),
                }

            sess["extracted_context"]["Lịch trình & Cam kết"] = msg_text[:90]
            goal_title = sess["extracted_context"].get("Mục tiêu trọng tâm", msg_text)[:100]
            draft = {
                "goal_type": "habit",
                "suggested_title": goal_title,
                "target_value": 48.0,
                "unit": "buổi",
                "frequency_per_week": 4,
                "is_hard_habit": bool(payload.get("is_hard_habit", True)),
                "daily_throughput_limit": payload.get("daily_throughput_limit"),
                "needs_clarification": False,
                "clarifying_questions": [],
                "assumptions": [
                    "Cá nhân hóa cho quỹ rảnh 3.0 giờ/ngày, giữ trọn ngày nghỉ Chủ nhật.",
                    *(["Đã tích hợp nội dung từ nguồn tài liệu đính kèm."] if active_srcs else ["Áp dụng lộ trình tăng tiến chuẩn chuyên gia."]),
                ],
                "uncertainties": ["Tuần đầu tiên nên tập trung làm quen nhịp độ trước khi tăng tải."],
                "milestones": [
                    {"title": "Giai đoạn 1: Khởi động & chuẩn hóa thói quen", "order_index": 1, "estimated_hours": 6.0, "depends_on_order": None, "deadline_offset_days": 14},
                    {"title": "Giai đoạn 2: Tăng tốc & đo lường tiến bộ", "order_index": 2, "estimated_hours": 12.0, "depends_on_order": 1, "deadline_offset_days": 45},
                ],
                "monthly_targets": [{"month": 1, "target": 16.0, "unit": "buổi"}],
                "weekly_targets": [{"week": 1, "target": 4.0, "unit": "buổi"}],
                "daily_sample_tasks": [{"day_offset": 0, "title": f"Thực hiện phiên tiêu chuẩn: {goal_title[:55]}", "estimated_minutes": 45, "is_hard_habit": True}],
            }
            cap = {"is_overloaded": False, "free_hours_per_day": 3.0, "daily_limit_minutes": 180, "overloaded_days_count": 0, "recommendations": []}
            sess["latest_draft"] = draft
            sess["capacity_warning"] = cap
            ai_msg = {
                "id": len(sess["messages"]) + 1,
                "role": "assistant",
                "content": (
                    "🎯 **Mình đã tổng hợp xong Kế hoạch Cá nhân hóa cho bạn!**\n\n"
                    "- **Tần suất đề xuất:** 4 buổi/tuần (45 phút/buổi), bảo toàn ngày nghỉ Chủ nhật.\n"
                    "- **Kỷ luật thực thi:** Ghim ưu tiên đầu ngày để không bị công việc phát sinh lấn át.\n\n"
                    "👉 Mời bạn kiểm tra khung **Duyệt & Lưu Kế hoạch Cá nhân hóa** ngay bên dưới để xác nhận đưa vào lịch nhé!"
                ),
                "citations": citations,
                "follow_up_questions": [],
                "quick_replies": ["Giảm xuống 3 buổi/tuần cho nhẹ nhàng hơn", "Tăng lên 5 buổi/tuần"],
                "readiness_score": 95,
                "discovery_stage": "plan_generated",
            }
            sess["messages"].append(ai_msg)
            return {
                "session_id": sid,
                "pillar_id": pillar_id,
                "engine_used": "mock_expert",
                "message": ai_msg,
                "extracted_context": sess["extracted_context"],
                "proposed_plan": draft,
                "capacity_warning": cap,
            }
        return self._request("POST", "/expert/chat", json=payload)
