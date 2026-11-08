import requests
from typing import Optional, Dict, Any, List

class APIClient:
    """Lớp giao tiếp REST API với chế độ Mock Data dành cho Streamlit UI."""
    def __init__(self, base_url: str = "http://localhost:8000/api/v1", use_mock: bool = True):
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

    # --- AUTHENTICATION & PROFILE ---
    def login(self, username: str, password: str) -> Dict[str, Any]:
        if self.use_mock:
            if username and password:
                self.token = "mock_jwt_token_dong_day1"
                return {
                    "access_token": self.token,
                    "token_type": "bearer",
                    "user": {"id": 1, "username": username, "email": f"{username}@example.com", "timezone": "Asia/Ho_Chi_Minh"}
                }
            raise Exception("Tên đăng nhập hoặc mật khẩu không hợp lệ.")
        
        res = requests.post(f"{self.base_url}/auth/login", data={"username": username, "password": password})
        res.raise_for_status()
        data = res.json()
        self.token = data.get("access_token")
        return data

    def register(self, user_data: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            return {"message": "Đăng ký tài khoản thành công!", "user_id": 1}
        res = requests.post(f"{self.base_url}/auth/register", json=user_data)
        res.raise_for_status()
        return res.json()

    def update_profile(self, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            return {"status": "success", "message": "Cập nhật hồ sơ thành công!"}
        res = requests.put(f"{self.base_url}/auth/profile", json=profile_data, headers=self._get_headers())
        res.raise_for_status()
        return res.json()

    def get_telegram_link_code(self) -> str:
        if self.use_mock:
            return "TG-8899"
        res = requests.post(f"{self.base_url}/auth/telegram-link-code", headers=self._get_headers())
        res.raise_for_status()
        return res.json().get("code", "TG-0000")

    # --- LIFE AUDIT & PILLARS ---
    def get_pillars(self) -> List[Dict[str, Any]]:
        if self.use_mock:
            return [
                {"id": 1, "name": "Sức khỏe", "description": "Rèn luyện thể chất, giấc ngủ và chế độ dinh dưỡng"},
                {"id": 2, "name": "Sự nghiệp & Tài chính", "description": "Phát triển công việc, kỹ năng chuyên môn và tài chính"},
                {"id": 3, "name": "Mối quan hệ", "description": "Gia đình, bạn bè và mạng lưới kết nối xã hội"},
                {"id": 4, "name": "Phát triển bản thân", "description": "Đọc sách, học tập kỹ năng mới và sở thích cá nhân"}
            ]
        res = requests.get(f"{self.base_url}/pillars", headers=self._get_headers())
        res.raise_for_status()
        return res.json()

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
        res = requests.get(f"{self.base_url}/audit", headers=self._get_headers())
        res.raise_for_status()
        return res.json()

    def save_life_audit(self, audit_payload: Dict[str, Any]) -> Dict[str, Any]:
        if self.use_mock:
            return {"status": "success", "message": "Đã lưu Life Audit thành công!"}
        res = requests.post(f"{self.base_url}/audit", json=audit_payload, headers=self._get_headers())
        res.raise_for_status()
        return res.json()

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
        res = requests.get(f"{self.base_url}/tasks/today", headers=self._get_headers())
        res.raise_for_status()
        return res.json()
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
        
        res = requests.get(f"{self.base_url}/reports/monthly-tracker", headers=self._get_headers())
        res.raise_for_status()
        return res.json()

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
        
        res = requests.get(f"{self.base_url}/goals/hierarchy", headers=self._get_headers())
        res.raise_for_status()
        return res.json()
    # --- EVIDENCE UPLOAD ---
    def upload_evidence(self, task_id: int, file) -> Dict[str, Any]:
        """Tải ảnh minh chứng thực thi nhiệm vụ lên hệ thống."""
        if self.use_mock:
            return {
                "status": "success",
                "message": f"Đã nhận minh chứng cho nhiệm vụ #{task_id}!",
                "ai_extracted": "Ảnh hợp lệ (Ví dụ: Đã xác minh hoàn thành)",
                "confidence": 0.95
            }
        
        files = {"file": (file.name, file.getvalue(), file.type)}
        headers = {}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
            
        res = requests.post(
            f"{self.base_url}/evidence/upload", 
            data={"task_id": task_id}, 
            files=files, 
            headers=headers
        )
        res.raise_for_status()
        return res.json()