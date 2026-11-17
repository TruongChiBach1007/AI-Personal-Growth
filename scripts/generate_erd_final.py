"""
Script xuất sơ đồ quan hệ thực thể bản cuối (docs/erd.png) cho AI Personal Operating System.
Đồng bộ 100% với app/models.py và Alembic Head v5 (e5a7c1d9f3b6).

Cách chạy:
    python scripts/generate_erd_final.py
"""
import os
from pathlib import Path
from typing import Dict, List, Tuple
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_PATH = ROOT_DIR / "docs" / "erd.png"


def _load_font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    candidates = (
        [
            r"C:\Windows\Fonts\segoeuib.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
    )
    for path in candidates:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


TABLES: Dict[str, Dict] = {
    "pillars": {
        "x": 70,
        "y": 150,
        "w": 470,
        "color": "#0F766E",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT NULL -> users.id (CASCADE)"),
            ("UQ", "code", "VARCHAR(50)"),
            ("", "name", "VARCHAR(150)"),
            ("", "description", "TEXT"),
        ],
    },
    "users": {
        "x": 650,
        "y": 150,
        "w": 560,
        "color": "#1D4ED8",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("UQ", "email", "VARCHAR(255) NOT NULL"),
            ("", "full_name", "VARCHAR(150)"),
            ("", "hashed_password", "VARCHAR(255)"),
            ("", "timezone", "VARCHAR(64)"),
            ("", "free_hours_per_day", "FLOAT (default 3.0)"),
            ("", "rest_days_json", "VARCHAR(100)"),
            ("", "morning_reminder_time", "VARCHAR(10)"),
            ("", "evening_reminder_time", "VARCHAR(10)"),
            ("UQ", "telegram_chat_id", "VARCHAR(64) NULL"),
            ("", "telegram_link_code", "VARCHAR(32) NULL"),
            ("UQ", "google_sub", "VARCHAR(255) NULL"),
            ("", "occupation", "VARCHAR(255) NULL"),
            ("", "main_goal", "TEXT NULL"),
            ("", "interests_json", "TEXT NULL"),
            ("", "health_status", "VARCHAR(64) NULL"),
            ("", "health_note", "TEXT NULL"),
            ("", "onboarding_completed", "BOOLEAN NULL"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "life_audits": {
        "x": 1330,
        "y": 150,
        "w": 520,
        "color": "#0F766E",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("FK", "pillar_id", "INT -> pillars.id (CASCADE)"),
            ("", "score", "INT (1..10)"),
            ("", "current_state", "TEXT"),
            ("", "gap", "TEXT"),
            ("", "priority_group", "focus | maintain | develop"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "notifications": {
        "x": 1970,
        "y": 150,
        "w": 560,
        "color": "#B45309",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("", "notification_type", "VARCHAR(50)"),
            ("UQ", "dedup_key", "VARCHAR(150) UNIQUE"),
            ("", "message_text", "TEXT"),
            ("", "status", "pending | sent | failed"),
            ("", "retry_count", "INT (max_retries=3)"),
            ("", "last_error", "TEXT NULL"),
            ("", "scheduled_at", "DATETIME"),
            ("", "sent_at", "DATETIME NULL"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "goals": {
        "x": 70,
        "y": 760,
        "w": 560,
        "color": "#4338CA",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("FK", "pillar_id", "INT -> pillars.id (RESTRICT)"),
            ("FK", "parent_id", "INT NULL -> goals.id (CASCADE)"),
            ("", "title", "VARCHAR(255)"),
            ("", "description", "TEXT"),
            ("", "level", "year | month | week | day"),
            ("", "goal_type", "measurable | project | habit"),
            ("", "target_value / current_value", "FLOAT"),
            ("", "unit", "VARCHAR(50)"),
            ("", "frequency_per_week", "INT NULL"),
            ("", "is_hard_habit", "BOOLEAN"),
            ("", "daily_throughput_limit", "FLOAT NULL"),
            ("", "start_date / deadline", "DATE"),
            ("", "verification_level", "required | encouraged | auto"),
            ("", "assumptions_json", "TEXT"),
            ("", "is_locked / version", "BOOLEAN / INT"),
            ("", "status", "VARCHAR(32)"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "milestones": {
        "x": 750,
        "y": 760,
        "w": 510,
        "color": "#4338CA",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "goal_id", "INT -> goals.id (CASCADE)"),
            ("", "title", "VARCHAR(255)"),
            ("", "order_index", "INT"),
            ("", "estimated_hours", "FLOAT"),
            ("FK", "depends_on_id", "INT NULL -> milestones.id"),
            ("", "deadline", "DATE"),
            ("", "is_completed", "BOOLEAN"),
        ],
    },
    "tasks": {
        "x": 1380,
        "y": 760,
        "w": 560,
        "color": "#0369A1",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("FK", "goal_id", "INT -> goals.id (CASCADE)"),
            ("FK", "milestone_id", "INT NULL -> milestones.id"),
            ("", "title", "VARCHAR(255)"),
            ("", "due_date", "DATE"),
            ("", "estimated_minutes", "INT"),
            ("", "target_value / completed_value", "FLOAT"),
            ("", "unit", "VARCHAR(50)"),
            ("", "is_hard_habit / priority_rank", "BOOL / INT"),
            ("", "status", "pending | completed | missed..."),
            ("", "incomplete_reason_type", "unwilling | no_time | unable"),
            ("", "incomplete_reason_note", "TEXT NULL"),
            ("", "requires_evidence", "BOOLEAN"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "evidence": {
        "x": 2060,
        "y": 760,
        "w": 560,
        "color": "#BE123C",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("FK", "task_id", "INT -> tasks.id (CASCADE)"),
            ("", "evidence_type", "image | document | link | note"),
            ("", "file_path_or_url", "VARCHAR(500)"),
            ("UQ", "file_hash", "SHA-256 UQ(user_id, file_hash)"),
            ("", "ai_extracted_json", "TEXT"),
            ("", "ai_confidence", "FLOAT (0.0..1.0)"),
            ("", "status", "accepted | needs_confirmation..."),
            ("", "appeal_flag / appeal_note", "BOOL / TEXT"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "plan_revisions": {
        "x": 120,
        "y": 1410,
        "w": 550,
        "color": "#6D28D9",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "goal_id", "INT -> goals.id (CASCADE)"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("", "version", "INT"),
            ("", "reason", "TEXT NOT NULL"),
            ("", "previous_snapshot_json", "TEXT NOT NULL"),
            ("", "new_snapshot_json", "TEXT NOT NULL"),
            ("", "confirmed_at", "DATETIME"),
        ],
    },
    "progress": {
        "x": 810,
        "y": 1410,
        "w": 550,
        "color": "#047857",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("FK", "goal_id", "INT -> goals.id (CASCADE)"),
            ("FK", "task_id", "INT NULL -> tasks.id"),
            ("", "delta_value / new_value", "FLOAT"),
            ("", "source", "web | telegram | ai_vision"),
            ("", "note", "TEXT NULL"),
            ("", "created_at", "DATETIME"),
        ],
    },
    "reviews": {
        "x": 1500,
        "y": 1410,
        "w": 550,
        "color": "#B45309",
        "cols": [
            ("PK", "id", "INT AUTO_INCREMENT"),
            ("FK", "user_id", "INT -> users.id (CASCADE)"),
            ("", "review_type", "daily | weekly | monthly | yearly"),
            ("", "period_start / period_end", "DATE"),
            ("", "completion_rate / evidence_rate", "FLOAT"),
            ("", "summary_stats_json", "TEXT"),
            ("", "ai_feedback", "TEXT NULL"),
            ("", "created_at", "DATETIME"),
        ],
    },
}

HEADER_H = 44
ROW_H = 26
PAD_BOTTOM = 12


def _table_box(name: str) -> Tuple[int, int, int, int]:
    t = TABLES[name]
    h = HEADER_H + len(t["cols"]) * ROW_H + PAD_BOTTOM
    return t["x"], t["y"], t["x"] + t["w"], t["y"] + h


def _draw_orthogonal_rel(
    draw: ImageDraw.ImageDraw,
    points: List[Tuple[int, int]],
    color: str = "#64748B",
    start_label: str = "1",
    end_label: str = "N",
    font: ImageFont.ImageFont = None,
) -> None:
    draw.line(points, fill=color, width=3)
    x2, y2 = points[-1]
    x1, y1 = points[-2]
    if abs(x2 - x1) >= abs(y2 - y1):
        direction = 1 if x2 >= x1 else -1
        arrow = [
            (x2, y2),
            (x2 - 12 * direction, y2 - 6),
            (x2 - 12 * direction, y2 + 6),
        ]
    else:
        direction = 1 if y2 >= y1 else -1
        arrow = [
            (x2, y2),
            (x2 - 6, y2 - 12 * direction),
            (x2 + 6, y2 - 12 * direction),
        ]
    draw.polygon(arrow, fill=color)

    if font:
        sx, sy = points[0]
        draw.text((sx + 6, sy - 20), start_label, fill="#0F172A", font=font)
        draw.text((x2 - 18, y2 - 22), end_label, fill="#0F172A", font=font)


def generate_erd() -> Path:
    width, height = 2720, 1780
    img = Image.new("RGB", (width, height), "#F8FAFC")
    draw = ImageDraw.Draw(img)

    f_title = _load_font(30, bold=True)
    f_sub = _load_font(17, bold=False)
    f_tbl = _load_font(18, bold=True)
    f_col = _load_font(15, bold=False)
    f_badge = _load_font(13, bold=True)

    # Banner tiêu đề
    draw.rectangle([0, 0, width, 110], fill="#0F172A")
    draw.text(
        (70, 22),
        "AI PERSONAL OPERATING SYSTEM — ENTITY RELATIONSHIP DIAGRAM (FINAL v5)",
        fill="#FFFFFF",
        font=f_title,
    )
    draw.text(
        (70, 66),
        "11 Core Tables  |  MySQL 8.0 (InnoDB, utf8mb4_unicode_ci) & TiDB Cloud  |  Alembic Head: e5a7c1d9f3b6  |  Author: Phan Minh Duy",
        fill="#94A3B8",
        font=f_sub,
    )

    # Vẽ các đường liên kết khóa ngoại
    _draw_orthogonal_rel(draw, [(650, 210), (540, 210)], "#0F766E", "1", "N", f_badge)
    _draw_orthogonal_rel(draw, [(1210, 210), (1330, 210)], "#0F766E", "1", "N", f_badge)
    _draw_orthogonal_rel(
        draw, [(300, 150), (300, 128), (1590, 128), (1590, 150)], "#0F766E", "1", "N", f_badge
    )
    _draw_orthogonal_rel(
        draw, [(1210, 175), (1270, 175), (1270, 134), (2250, 134), (2250, 150)], "#B45309", "1", "N", f_badge
    )
    _draw_orthogonal_rel(
        draw, [(650, 660), (610, 660), (610, 725), (350, 725), (350, 760)], "#1D4ED8", "1", "N", f_badge
    )
    _draw_orthogonal_rel(
        draw, [(220, 310), (220, 760)], "#0F766E", "1", "N", f_badge
    )
    _draw_orthogonal_rel(
        draw, [(70, 860), (32, 860), (32, 960), (70, 960)], "#4338CA", "1", "N", f_badge
    )
    _draw_orthogonal_rel(draw, [(630, 815), (750, 815)], "#4338CA", "1", "N", f_badge)
    _draw_orthogonal_rel(
        draw, [(630, 740), (1660, 740), (1660, 760)], "#0369A1", "1", "N", f_badge
    )
    _draw_orthogonal_rel(draw, [(1260, 845), (1380, 845)], "#0369A1", "1", "N", f_badge)
    _draw_orthogonal_rel(draw, [(1940, 845), (2060, 845)], "#BE123C", "1", "N", f_badge)
    _draw_orthogonal_rel(draw, [(350, 1295), (350, 1410)], "#6D28D9", "1", "N", f_badge)
    _draw_orthogonal_rel(
        draw, [(630, 1250), (700, 1250), (700, 1365), (1085, 1365), (1085, 1410)], "#047857", "1", "N", f_badge
    )
    _draw_orthogonal_rel(
        draw, [(1660, 1185), (1660, 1365), (1180, 1365), (1180, 1410)], "#047857", "1", "N", f_badge
    )
    _draw_orthogonal_rel(
        draw, [(1210, 680), (1315, 680), (1315, 1345), (2000, 1345), (2000, 1410)], "#B45309", "1", "N", f_badge
    )

    # Vẽ 11 bảng
    badge_colors = {
        "PK": ("#FEF3C7", "#92400E"),
        "FK": ("#DBEAFE", "#1E40AF"),
        "UQ": ("#FCE7F3", "#9D174D"),
    }

    for tbl_name, cfg in TABLES.items():
        x1, y1, x2, y2 = _table_box(tbl_name)
        draw.rounded_rectangle([x1 + 4, y1 + 4, x2 + 4, y2 + 4], radius=10, fill="#CBD5E1")
        draw.rounded_rectangle(
            [x1, y1, x2, y2], radius=10, fill="#FFFFFF", outline="#94A3B8", width=2
        )
        draw.rounded_rectangle([x1, y1, x2, y1 + HEADER_H], radius=10, fill=cfg["color"])
        draw.rectangle([x1, y1 + HEADER_H - 10, x2, y1 + HEADER_H], fill=cfg["color"])
        draw.text((x1 + 16, y1 + 11), tbl_name.upper(), fill="#FFFFFF", font=f_tbl)

        for idx, (tag, col_name, col_type) in enumerate(cfg["cols"]):
            ry = y1 + HEADER_H + idx * ROW_H + 4
            if idx % 2 == 1:
                draw.rectangle([x1 + 2, ry - 2, x2 - 2, ry + ROW_H - 4], fill="#F8FAFC")

            if tag in badge_colors:
                bg, fg = badge_colors[tag]
                draw.rounded_rectangle([x1 + 12, ry + 1, x1 + 44, ry + 19], radius=4, fill=bg)
                draw.text((x1 + 18, ry + 2), tag, fill=fg, font=f_badge)

            draw.text((x1 + 54, ry + 1), col_name, fill="#0F172A", font=f_col)
            type_w = draw.textlength(col_type, font=f_col)
            draw.text((x2 - type_w - 14, ry + 1), col_type, fill="#64748B", font=f_col)

    # Hộp chú thích (Legend)
    lx1, ly1, lx2, ly2 = 2130, 1410, 2650, 1690
    draw.rounded_rectangle(
        [lx1, ly1, lx2, ly2], radius=10, fill="#FFFFFF", outline="#94A3B8", width=2
    )
    draw.rounded_rectangle([lx1, ly1, lx2, ly1 + 42], radius=10, fill="#1E293B")
    draw.rectangle([lx1, ly1 + 32, lx2, ly1 + 42], fill="#1E293B")
    draw.text((lx1 + 16, ly1 + 10), "CHÚ THÍCH KIẾN TRÚC & RÀNG BUỘC", fill="#FFFFFF", font=f_tbl)

    notes = [
        ("PK", "Khóa chính tự tăng (AUTO_INCREMENT)"),
        ("FK", "Khóa ngoại (CASCADE / RESTRICT / SET NULL)"),
        ("UQ", "Ràng buộc duy nhất (uq_evidence_user_hash, dedup_key)"),
        ("1..N", "Cây mục tiêu 4 cấp: Year -> Month -> Week -> Day"),
        ("IDX", "13 chỉ mục tối ưu (Benchmark 5,000 tasks < 28ms)"),
    ]
    for i, (k, desc) in enumerate(notes):
        ny = ly1 + 56 + i * 40
        draw.rounded_rectangle([lx1 + 16, ny, lx1 + 62, ny + 24], radius=5, fill="#E2E8F0")
        draw.text((lx1 + 24, ny + 4), k, fill="#0F172A", font=f_badge)
        draw.text((lx1 + 74, ny + 3), desc, fill="#334155", font=f_col)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUTPUT_PATH, format="PNG")
    return OUTPUT_PATH


if __name__ == "__main__":
    saved = generate_erd()
    print(f"Đã xuất sơ đồ ERD bản cuối thành công: {saved}")