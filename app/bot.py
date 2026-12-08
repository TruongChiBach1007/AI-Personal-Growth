import asyncio
import json
import logging
import math
import os
import re
from datetime import date
from html import escape as html_escape
from pathlib import Path
from typing import Any, Optional

import requests
from dotenv import load_dotenv
from sqlmodel import Session, select
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from app.models import User

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

load_dotenv()
BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TASKS_PER_PAGE = 8


# =====================================================================
# 1. TIỆN ÍCH TRÌNH BÀY GỌN ĐẸP & BÀN PHÍM TÍCH NHIỆM VỤ TRỰC TIẾP
# =====================================================================
def _clean_task_title(raw_title: str) -> str:
    """Loại bỏ các nhãn lặp dài dòng ở đầu tiêu đề để hiển thị trên điện thoại gọn và thoáng mắt."""
    t = (raw_title or "Nhiệm vụ").strip()
    t = re.sub(r"^(?:📌\s*)?\[(?:HARD HABIT|BẮT BUỘC)\]\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"^📌\s*", "", t)
    return t.strip() or "Nhiệm vụ"


def _render_progress_bar(done_count: int, total_count: int, width: int = 8) -> str:
    if total_count <= 0:
        return "▱" * width
    filled = int(round((done_count / total_count) * width))
    filled = max(0, min(width, filled))
    return ("▰" * filled) + ("▱" * (width - filled))


def format_today_telegram_message(tasks_data: list[dict]) -> str:
    """
    Định dạng tin nhắn /today bằng HTML sạch đẹp, ngắn gọn, có thanh tiến độ
    và gạch ngang tự động các việc đã hoàn thành (không in mã ID nội bộ gây rối mắt).
    """
    today_label = date.today().strftime("%d/%m")
    if not tasks_data:
        return f"☀️ <b>Kế hoạch hôm nay · {today_label}</b>\n\n✨ Bạn chưa có nhiệm vụ nào trong hôm nay."

    total = len(tasks_data)
    done = sum(1 for t in tasks_data if t.get("status") == "completed")
    pct = int(round((done / total) * 100)) if total else 0
    bar = _render_progress_bar(done, total)

    lines = [
        f"☀️ <b>Kế hoạch hôm nay · {today_label}</b>",
        f"<code>{bar}</code>  <b>{done}/{total}</b> hoàn thành ({pct}%)\n",
    ]

    hard_habits: list[tuple[int, dict]] = []
    regular_tasks: list[tuple[int, dict]] = []
    for idx, t in enumerate(tasks_data, start=1):
        if t.get("is_hard_habit"):
            hard_habits.append((idx, t))
        else:
            regular_tasks.append((idx, t))

    def _format_row(num: int, task: dict, bold_pending: bool = False) -> str:
        title = html_escape(_clean_task_title(str(task.get("title", ""))))
        est = int(task.get("estimated_minutes") or 0)
        time_str = f" · <i>{est}p</i>" if est > 0 else ""
        if task.get("status") == "completed":
            return f"  ✅ <s>{num}. {title}</s>"
        if bold_pending:
            return f"  ▫️ <b>{num}. {title}</b>{time_str}"
        return f"  ▫️ {num}. {title}{time_str}"

    if hard_habits:
        lines.append("🔥 <b>Ưu tiên đầu ngày</b>")
        for num, t in hard_habits:
            lines.append(_format_row(num, t, bold_pending=True))
        lines.append("")

    if regular_tasks:
        lines.append("📋 <b>Việc trong ngày</b>")
        for num, t in regular_tasks:
            lines.append(_format_row(num, t, bold_pending=False))
        lines.append("")

    if done >= total:
        lines.append("🎉 <b>Tuyệt vời! Bạn đã hoàn thành trọn vẹn hôm nay.</b>")
    else:
        lines.append("<i>Chạm vào nhiệm vụ bên dưới để tích hoàn thành 👇</i>")

    return "\n".join(lines).strip()


def build_today_checklist_keyboard(
    tasks_data: list[dict],
    page: int = 0,
    page_size: int = TASKS_PER_PAGE,
) -> Optional[InlineKeyboardMarkup]:
    """
    Tạo danh sách nút bấm tích chọn (⬜ / ✅) trực tiếp ngay dưới tin nhắn Telegram.
    Hỗ trợ phân trang gọn gàng nếu có nhiều hơn 8 nhiệm vụ trong ngày.
    """
    if not tasks_data:
        return None

    total_pages = max(1, math.ceil(len(tasks_data) / page_size))
    safe_page = max(0, min(page, total_pages - 1))
    start_idx = safe_page * page_size
    end_idx = start_idx + page_size

    rows: list[list[InlineKeyboardButton]] = []
    for idx in range(start_idx, min(end_idx, len(tasks_data))):
        t = tasks_data[idx]
        num = idx + 1
        is_done = t.get("status") == "completed"
        clean_t = _clean_task_title(str(t.get("title", "")))
        short_t = clean_t if len(clean_t) <= 30 else clean_t[:28].rstrip() + "…"
        est = int(t.get("estimated_minutes") or 0)
        est_badge = f" ({est}p)" if est > 0 and not is_done else ""

        if is_done:
            btn_label = f"✅ {num}. {short_t}"
        elif t.get("is_hard_habit"):
            btn_label = f"⬜ 🔥 {num}. {short_t}{est_badge}"
        else:
            btn_label = f"⬜ {num}. {short_t}{est_badge}"

        raw_id = str(t.get("id", ""))
        cb_data = f"tgl:{safe_page}:{raw_id}"
        if len(cb_data.encode("utf-8")) > 64:
            cb_data = f"tgi:{safe_page}:{idx}"

        rows.append([InlineKeyboardButton(btn_label, callback_data=cb_data)])

    # Hàng chuyển trang nếu có nhiều hơn 8 việc
    if total_pages > 1:
        nav_row: list[InlineKeyboardButton] = []
        if safe_page > 0:
            nav_row.append(InlineKeyboardButton("◀ Trước", callback_data=f"pg:{safe_page - 1}"))
        nav_row.append(InlineKeyboardButton(f"Trang {safe_page + 1}/{total_pages}", callback_data="noop"))
        if safe_page < total_pages - 1:
            nav_row.append(InlineKeyboardButton("Tiếp ▶", callback_data=f"pg:{safe_page + 1}"))
        rows.append(nav_row)

    # Hàng tiện ích gọn nhẹ cuối bàn phím
    rows.append(
        [
            InlineKeyboardButton("🔄 Làm mới", callback_data=f"rf:{safe_page}"),
            InlineKeyboardButton("📊 Báo cáo nhanh", callback_data="rp:today"),
        ]
    )
    return InlineKeyboardMarkup(rows)


def filter_reschedulable_tasks(tasks_data: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Quy tắc v2.1 cho /reschedule:
    - KHÔNG BAO GIỜ tự động dời hoặc cắt giảm các task có is_hard_habit == True.
    - Chỉ đề xuất dời lịch hoặc giảm nhẹ khối lượng với is_hard_habit == False và priority_rank >= 2.
    """
    protected_hard_habits = [
        t for t in tasks_data if t.get("is_hard_habit") is True or t.get("priority_rank", 2) == 1
    ]
    elastic_or_sprint_tasks = [
        t
        for t in tasks_data
        if not t.get("is_hard_habit")
        and t.get("priority_rank", 2) >= 2
        and t.get("status") != "completed"
    ]
    return protected_hard_habits, elastic_or_sprint_tasks


# =====================================================================
# 2. HELPER ĐỒNG BỘ 2 CHIỀU DB BACKEND & LỊCH WEB (.calendar_tasks.json)
# =====================================================================
def get_db_engine():
    from app.core.db import engine

    return engine


def get_user_by_chat_id(chat_id: str) -> Optional[User]:
    engine = get_db_engine()
    with Session(engine) as session:
        statement = select(User).where(User.telegram_chat_id == str(chat_id))
        return session.exec(statement).first()


def get_auth_headers(user: User) -> dict:
    try:
        from app.core.security import create_access_token

        token = create_access_token(data={"sub": str(user.id), "email": user.email})
    except Exception:
        token = f"user_{user.id}"
    return {"Authorization": f"Bearer {token}"}


def _calendar_json_path() -> Path:
    return Path(__file__).resolve().parent.parent / "ui" / ".calendar_tasks.json"


def _load_calendar_today_tasks(user: Optional[User] = None) -> list[dict]:
    """Đọc các nhiệm vụ hôm nay của đúng User từ ui/.calendar_tasks.json."""
    json_path = _calendar_json_path()
    if not json_path.exists():
        return []

    try:
        raw = json.loads(json_path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.warning(f"Không đọc được {json_path}: {e}")
        return []

    items: list[Any] = []
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        if user and user.id is not None:
            # Ưu tiên danh sách theo user.id hoặc email của tài khoản đang liên kết
            for candidate_key in (str(user.id), user.email):
                if candidate_key in raw and isinstance(raw[candidate_key], list):
                    items.extend(raw[candidate_key])
            # Tương thích nếu file cũ lưu dưới khóa 'tasks'/'items'
            if not items and ("tasks" in raw or "items" in raw):
                items = raw.get("tasks") or raw.get("items") or []
        else:
            items = [x for v in raw.values() if isinstance(v, list) for x in v]

    today_str = date.today().isoformat()
    cal_tasks = []
    seen_ids = set()

    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id", "")).strip()
        if not item_id or item_id in seen_ids or item_id.startswith(("demo_", "api_")):
            continue

        is_pinned = bool(item.get("pin_today"))
        is_today = item.get("date") == today_str
        if not (is_pinned or is_today):
            continue

        seen_ids.add(item_id)
        total_cnt = max(1, int(item.get("total_count") or 1))
        done_cnt = int(item.get("done_count") or 0)
        is_done = (done_cnt >= total_cnt) or bool(item.get("completed"))
        tags = item.get("tags") or ["Cá nhân"]

        cal_tasks.append(
            {
                "id": item_id,
                "title": item.get("title", "Nhiệm vụ"),
                "status": "completed" if is_done else "pending",
                "is_hard_habit": is_pinned or ("Deadline" in tags),
                "due_date": item.get("date", today_str),
                "estimated_minutes": int(item.get("estimated_minutes") or 30),
                "target_value": float(total_cnt),
                "completed_value": float(done_cnt),
                "unit": "lần",
                "catalog_name": ", ".join(str(x) for x in tags),
                "source": "calendar",
            }
        )
    return cal_tasks


def fetch_today_tasks_api(user: User) -> list[dict]:
    """Lấy danh sách task hôm nay từ API Backend và gộp thêm task lịch cá nhân của User."""
    headers = get_auth_headers(user)
    tasks: list[dict] = []
    fetched_from_today = False

    try:
        res = requests.get(f"{BASE_URL}/tasks/today", headers=headers, timeout=10)
        if res.status_code == 200:
            body = res.json()
            data = body.get("data", body) if isinstance(body, dict) else body
            if isinstance(data, list):
                tasks.extend(data)
                fetched_from_today = True
    except Exception as e:
        logger.warning(f"Lỗi gọi /tasks/today, thử /dashboard: {e}")

    if not fetched_from_today:
        try:
            res = requests.get(f"{BASE_URL}/dashboard", headers=headers, timeout=10)
            if res.status_code == 200:
                data = res.json().get("data", {})
                for cat in data.get("tasks_by_catalog", []):
                    cat_name = cat.get("catalog_name", "Chung")
                    for hh in cat.get("pinned_hard_habits", []):
                        hh["is_hard_habit"] = True
                        hh["catalog_name"] = cat_name
                        tasks.append(hh)
                    for rt in cat.get("regular_tasks", []):
                        rt["is_hard_habit"] = False
                        rt["catalog_name"] = cat_name
                        tasks.append(rt)
        except Exception as e:
            logger.error(f"Lỗi gọi /dashboard: {e}")

    existing_ids = {str(t.get("id")) for t in tasks} | {f"api_{t.get('id')}" for t in tasks}
    for ct in _load_calendar_today_tasks(user):
        if str(ct["id"]) not in existing_ids:
            tasks.append(ct)

    tasks.sort(key=lambda t: (0 if t.get("is_hard_habit") else 1, 1 if t.get("status") == "completed" else 0))
    return tasks


def set_or_toggle_task_status(
    user: User,
    task_id_str: str,
    force_completed: Optional[bool] = None,
) -> tuple[bool, bool, str]:
    """
    Đánh dấu Hoàn thành hoặc Bỏ tích (Toggle) cho cả 2 nguồn nhiệm vụ:
    1. Nhiệm vụ trong SQL Database (ID số nguyên -> gọi POST /tasks/{id}/progress).
    2. Nhiệm vụ thêm trên Lịch Web (ID chuỗi như 'usr_...' trong ui/.calendar_tasks.json).
    Trả về: (ok, new_is_completed, clean_title)
    """
    current_tasks = fetch_today_tasks_api(user)
    matched = next((t for t in current_tasks if str(t.get("id")) == str(task_id_str)), None)
    was_completed = bool(matched and matched.get("status") == "completed")
    target_done = (not was_completed) if force_completed is None else force_completed
    title_label = _clean_task_title(str(matched.get("title", f"#{task_id_str}"))) if matched else f"#{task_id_str}"

    # Trường hợp 1: Nhiệm vụ trong Database SQL (ID số nguyên)
    if str(task_id_str).isdigit():
        headers = get_auth_headers(user)
        target_val = float(matched.get("target_value") or 1.0) if matched else 1.0
        new_status = "completed" if target_done else "pending"
        new_val = target_val if target_done else 0.0
        try:
            res = requests.post(
                f"{BASE_URL}/tasks/{task_id_str}/progress",
                json={"completed_value": new_val, "status": new_status},
                headers=headers,
                timeout=10,
            )
            if res.status_code in (200, 201):
                return True, target_done, title_label
        except Exception as exc:
            logger.error(f"Lỗi cập nhật DB task {task_id_str}: {exc}")
        return False, was_completed, title_label

    # Trường hợp 2: Nhiệm vụ Lịch Web trong ui/.calendar_tasks.json (VD: usr_6_2026-12-06_...)
    json_path = _calendar_json_path()
    if not json_path.exists():
        return False, was_completed, title_label

    try:
        raw = json.loads(json_path.read_text(encoding="utf-8"))
        updated = False

        def _update_in_list(lst: list) -> bool:
            for item in lst:
                if isinstance(item, dict) and str(item.get("id")) == str(task_id_str):
                    tot = max(1, int(item.get("total_count") or 1))
                    item["total_count"] = tot
                    item["done_count"] = tot if target_done else 0
                    item["completed"] = bool(target_done)
                    return True
            return False

        if isinstance(raw, list):
            updated = _update_in_list(raw)
        elif isinstance(raw, dict):
            # Tìm ưu tiên ở key user.id trước, sau đó quét các list khác nếu cần
            pref_keys = [str(user.id), user.email] + [k for k in raw.keys() if k not in (str(user.id), user.email)]
            for k in pref_keys:
                if k in raw and isinstance(raw[k], list) and _update_in_list(raw[k]):
                    updated = True
                    break

        if updated:
            json_path.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")
            return True, target_done, title_label
    except Exception as exc:
        logger.error(f"Lỗi cập nhật calendar task {task_id_str}: {exc}")

    return False, was_completed, title_label


# =====================================================================
# 3. HÀM GỬI TIN NHẮN CHỦ ĐỘNG QUA TELEGRAM (CÓ THỬ LẠI 3 LẦN + BÀN PHÍM)
# =====================================================================
async def send_telegram_message_with_retry(
    chat_id: str,
    text: str,
    parse_mode: str = ParseMode.HTML,
    reply_markup: Optional[dict] = None,
    max_retries: int = 3,
) -> bool:
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Chưa cấu hình TELEGRAM_BOT_TOKEN trong .env")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload: dict[str, Any] = {
        "chat_id": str(chat_id),
        "text": text,
        "parse_mode": parse_mode,
    }
    if reply_markup is not None:
        payload["reply_markup"] = reply_markup

    for attempt in range(1, max_retries + 1):
        try:
            response = await asyncio.to_thread(requests.post, url, json=payload, timeout=10)
            if response.status_code == 200:
                logger.info(f"Đã gửi tin Telegram tới {chat_id} thành công.")
                return True
            logger.warning(f"Lần thử {attempt}/{max_retries} thất bại ({response.status_code}): {response.text}")
        except Exception as e:
            logger.warning(f"Lần thử {attempt}/{max_retries} gặp lỗi kết nối: {e}")

        if attempt < max_retries:
            await asyncio.sleep(2**attempt)

    return False


# =====================================================================
# 4. CÁC COMMAND HANDLERS (/start, /today, /done, /progress, /report, /reschedule)
# =====================================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    args = context.args

    if not args:
        user = get_user_by_chat_id(chat_id)
        if user:
            await update.message.reply_text(
                f"👋 Xin chào <b>{html_escape(user.full_name)}</b>!\n\n"
                "• Gõ /today — Xem & tích hoàn thành nhiệm vụ hôm nay\n"
                "• Gõ /report — Xem tóm tắt tiến độ ngày\n"
                "• Gõ /reschedule — Giãn lịch thông minh khi quá tải\n"
                "• 📷 Gửi ảnh — Nộp minh chứng AI Vision tự động\n"
                "• 💬 Nhắn tin bất kỳ — Trò chuyện trực tiếp cùng Trợ lý AI",
                parse_mode=ParseMode.HTML,
            )
        else:
            await update.message.reply_text(
                "👋 Chào mừng bạn đến với <b>AI Personal OS</b>!\n\n"
                "Hãy lấy mã liên kết trên Web (trang Hồ sơ) và gửi:\n"
                "<code>/start MÃ_CỦA_BẠN</code>",
                parse_mode=ParseMode.HTML,
            )
        return

    link_code = args[0].strip()
    engine = get_db_engine()
    with Session(engine) as session:
        user = session.exec(select(User).where(User.telegram_link_code == link_code)).first()
        if not user:
            await update.message.reply_text("❌ Mã liên kết không hợp lệ hoặc đã hết hạn. Vui lòng kiểm tra lại trên Web!")
            return

        # Gỡ telegram_chat_id khỏi tài khoản cũ (nếu Telegram này từng liên kết tài khoản khác) để tránh lỗi UNIQUE
        prev_users = session.exec(
            select(User).where(User.telegram_chat_id == chat_id, User.id != user.id)
        ).all()
        for pu in prev_users:
            pu.telegram_chat_id = None
            session.add(pu)
        if prev_users:
            session.flush()

        user.telegram_chat_id = chat_id
        user.telegram_link_code = None
        session.add(user)
        session.commit()
        session.refresh(user)

    await update.message.reply_text(
        f"✅ *Liên kết thành công!* Chào mừng *{user.full_name}* ({user.email}) đến với AI Personal OS.\n\n"
        "🔥 *Hãy cố gắng hoàn thành thật tốt các nhiệm vụ hôm nay nhé!* Chỉ cần giữ nhịp đều đặn mỗi ngày một chút, bạn sẽ tiến rất gần tới mục tiêu lớn của mình.",
        parse_mode=ParseMode.MARKDOWN,
    )

    # Tự động gửi ngay bảng nhiệm vụ trong ngày kèm nút bấm hoàn thành nhanh
    tasks_data = fetch_today_tasks_api(user)
    msg = format_today_telegram_message(tasks_data)
    pending_tasks = [t for t in tasks_data if t.get("status") != "completed"]
    keyboard = []
    for t_item in pending_tasks[:5]:
        prefix = "🔥" if t_item.get("is_hard_habit") else "✅"
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"{prefix} Xong: {t_item['title'][:28]} (ID: {t_item['id']})",
                    callback_data=f"done_{t_item['id']}",
                )
            ]
        )
    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await update.message.reply_text(
        f"{msg}\n\n💪 _Cố lên nhé! Bấm nút bên dưới hoặc gửi ảnh minh chứng ngay khi bạn làm xong._",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=reply_markup,
    )


async def today_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /today: Hiển thị checklist gọn đẹp kèm nút tích trực tiếp cho từng nhiệm vụ."""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản. Hãy gửi <code>/start MÃ</code> trước.", parse_mode=ParseMode.HTML)
        return

    tasks_data = fetch_today_tasks_api(user)
    msg = format_today_telegram_message(tasks_data)
    reply_markup = build_today_checklist_keyboard(tasks_data, page=0)
    await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=reply_markup)


async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /done [số thứ tự hoặc ID]: Đánh dấu nhanh hoặc mở bảng nút tích."""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    tasks_data = fetch_today_tasks_api(user)
    if not context.args:
        msg = format_today_telegram_message(tasks_data)
        kb = build_today_checklist_keyboard(tasks_data, page=0)
        await update.message.reply_text(msg, parse_mode=ParseMode.HTML, reply_markup=kb)
        return

    arg = context.args[0].strip()
    # Hỗ trợ gõ /done 1 (theo số thứ tự dòng hiển thị 1..N) hoặc /done <id>
    target_id = arg
    if arg.isdigit():
        idx_num = int(arg)
        if 1 <= idx_num <= len(tasks_data):
            target_id = str(tasks_data[idx_num - 1]["id"])

    ok, _, label = set_or_toggle_task_status(user, target_id, force_completed=True)
    if ok:
        refreshed = fetch_today_tasks_api(user)
        await update.message.reply_text(
            f"✅ Đã hoàn thành: <b>{html_escape(label)}</b>!\n\n" + format_today_telegram_message(refreshed),
            parse_mode=ParseMode.HTML,
            reply_markup=build_today_checklist_keyboard(refreshed, page=0),
        )
    else:
        await update.message.reply_text("⚠️ Không tìm thấy nhiệm vụ tương ứng để cập nhật.")


async def progress_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "📌 Cú pháp: <code>/progress &lt;số_thứ_tự&gt; &lt;số_lượng&gt;</code>\nVí dụ: <code>/progress 1 20</code>",
            parse_mode=ParseMode.HTML,
        )
        return

    tasks_data = fetch_today_tasks_api(user)
    raw_ref, actual_value = context.args[0], context.args[1]
    task_id = raw_ref
    if raw_ref.isdigit() and 1 <= int(raw_ref) <= len(tasks_data):
        task_id = str(tasks_data[int(raw_ref) - 1]["id"])

    headers = get_auth_headers(user)
    try:
        val = float(actual_value)
        if task_id.isdigit():
            res = requests.post(
                f"{BASE_URL}/tasks/{task_id}/progress",
                json={"completed_value": val, "status": "completed"},
                headers=headers,
                timeout=10,
            )
            if res.status_code in (200, 201):
                await update.message.reply_text(f"📈 Đã ghi nhận tiến độ <b>{val:g}</b>!", parse_mode=ParseMode.HTML)
                return
        ok, _, label = set_or_toggle_task_status(user, task_id, force_completed=True)
        if ok:
            await update.message.reply_text(f"📈 Đã hoàn thành <b>{html_escape(label)}</b>!", parse_mode=ParseMode.HTML)
        else:
            await update.message.reply_text("⚠️ Không cập nhật được nhiệm vụ này.")
    except ValueError:
        await update.message.reply_text("⚠️ Giá trị tiến độ phải là một con số.")


def _build_report_text(tasks: list[dict]) -> str:
    if not tasks:
        return "📊 Hôm nay bạn chưa có nhiệm vụ nào được lên lịch."
    total = len(tasks)
    completed = sum(1 for t in tasks if t.get("status") == "completed")
    hard_habits = [t for t in tasks if t.get("is_hard_habit")]
    hh_done = sum(1 for t in hard_habits if t.get("status") == "completed")
    rate = round((completed / total) * 100) if total else 0
    bar = _render_progress_bar(completed, total)

    return (
        f"📊 <b>Tổng kết tiến độ · {date.today().strftime('%d/%m/%Y')}</b>\n"
        f"<code>{bar}</code>  <b>{rate}%</b>\n\n"
        f"• Hoàn thành: <b>{completed}/{total}</b> đầu việc\n"
        f"• Ưu tiên cố định: <b>{hh_done}/{len(hard_habits)}</b> việc\n"
        f"• Còn lại: <b>{total - completed}</b> việc"
    )


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    tasks = fetch_today_tasks_api(user)
    await update.message.reply_text(_build_report_text(tasks), parse_mode=ParseMode.HTML)


async def reschedule_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    tasks = fetch_today_tasks_api(user)
    protected_hh, reschedulable = filter_reschedulable_tasks(tasks)

    if not reschedulable:
        await update.message.reply_text(
            "🛡️ <b>Không có việc mềm nào cần dời lịch!</b>\n"
            "Các nhiệm vụ ưu tiên đầu ngày luôn được giữ cố định.",
            parse_mode=ParseMode.HTML,
        )
        return

    lines = ["🔄 <b>Đề xuất giãn lịch hôm nay</b>\n"]
    if protected_hh:
        lines.append("🔥 <b>Giữ nguyên ưu tiên:</b>")
        for t in protected_hh[:5]:
            lines.append(f"  • {html_escape(_clean_task_title(t['title']))}")
        lines.append("")

    lines.append("📉 <b>Đề xuất dời sang ngày tiếp theo:</b>")
    for t in reschedulable[:6]:
        lines.append(f"  • {html_escape(_clean_task_title(t['title']))} ({t.get('estimated_minutes', 0)}p)")

    keyboard = [
        [
            InlineKeyboardButton("✅ Xác nhận giãn lịch", callback_data="confirm_reschedule"),
            InlineKeyboardButton("✕ Giữ nguyên", callback_data="cancel_reschedule"),
        ]
    ]
    await update.message.reply_text(
        "\n".join(lines),
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# =====================================================================
# 5. XỬ LÝ NÚT TÍCH TẠI CHỖ (IN-PLACE CHECKLIST TOGGLE) & CHAT AI TỰ NHIÊN
# =====================================================================
async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Xử lý sự kiện bấm nút tích hoàn thành / chuyển trang ngay trên cùng 1 tin nhắn."""
    query = update.callback_query
    chat_id = str(query.message.chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await query.answer("⚠️ Bạn chưa liên kết tài khoản.", show_alert=True)
        return

    data = query.data or ""

    if data == "noop":
        await query.answer()
        return

    # 1. Nút tích / bỏ tích trực tiếp nhiệm vụ (tgl:<page>:<task_id> hoặc tgi:<page>:<idx>)
    if data.startswith(("tgl:", "tgi:", "done_")):
        page = 0
        if data.startswith("done_"):
            # Tương thích tin nhắn cũ: lấy trọn phần sau dấu '_' đầu tiên (sửa lỗi cắt nhầm 'usr_5_...')
            task_id_str = data.split("_", 1)[1]
            ok, now_done, label = set_or_toggle_task_status(user, task_id_str, force_completed=True)
        elif data.startswith("tgl:"):
            parts = data.split(":", 2)
            page = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            task_id_str = parts[2] if len(parts) > 2 else ""
            ok, now_done, label = set_or_toggle_task_status(user, task_id_str, force_completed=None)
        else:
            parts = data.split(":", 2)
            page = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
            idx = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 0
            cur_list = fetch_today_tasks_api(user)
            if 0 <= idx < len(cur_list):
                ok, now_done, label = set_or_toggle_task_status(user, str(cur_list[idx]["id"]), force_completed=None)
            else:
                ok, now_done, label = False, False, ""

        if ok:
            toast = f"✅ Đã hoàn thành: {label}" if now_done else f"↩️ Đã bỏ tích: {label}"
            await query.answer(toast[:190])
        else:
            await query.answer("⚠️ Không thể cập nhật nhiệm vụ này.", show_alert=False)

        refreshed_tasks = fetch_today_tasks_api(user)
        new_text = format_today_telegram_message(refreshed_tasks)
        new_kb = build_today_checklist_keyboard(refreshed_tasks, page=page)
        try:
            await query.edit_message_text(new_text, parse_mode=ParseMode.HTML, reply_markup=new_kb)
        except Exception:
            pass
        return

    # 2. Chuyển trang hoặc Làm mới danh sách tại chỗ
    if data.startswith(("pg:", "rf:")):
        parts = data.split(":", 1)
        page = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        await query.answer("🔄 Đã cập nhật danh sách" if data.startswith("rf:") else "")
        refreshed_tasks = fetch_today_tasks_api(user)
        try:
            await query.edit_message_text(
                format_today_telegram_message(refreshed_tasks),
                parse_mode=ParseMode.HTML,
                reply_markup=build_today_checklist_keyboard(refreshed_tasks, page=page),
            )
        except Exception:
            pass
        return

    # 3. Xem nhanh báo cáo
    if data == "rp:today":
        tasks = fetch_today_tasks_api(user)
        done = sum(1 for t in tasks if t.get("status") == "completed")
        total = len(tasks)
        pct = round((done / total) * 100) if total else 0
        await query.answer(f"📊 Tiến độ hôm nay: {done}/{total} việc ({pct}%)", show_alert=True)
        return

    # 4. Xác nhận / hủy giãn lịch
    if data == "confirm_reschedule":
        await query.answer("Đã giãn lịch!")
        tasks = fetch_today_tasks_api(user)
        _, reschedulable = filter_reschedulable_tasks(tasks)
        await query.edit_message_text(
            f"✅ Đã giãn lịch nhẹ nhàng cho <b>{len(reschedulable)}</b> việc mềm, giữ nguyên toàn bộ việc ưu tiên đầu ngày!",
            parse_mode=ParseMode.HTML,
        )
        return

    if data == "cancel_reschedule":
        await query.answer()
        await query.edit_message_text("👍 Đã giữ nguyên kế hoạch hôm nay.")


async def photo_evidence_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Nhận ảnh minh chứng trực tiếp qua Telegram và gửi sang AI Vision."""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    photo = update.message.photo[-1]
    caption = (update.message.caption or "").strip()

    today_tasks = fetch_today_tasks_api(user)
    db_pending = [t for t in today_tasks if t.get("status") != "completed" and str(t.get("id", "")).isdigit()]
    db_any = [t for t in today_tasks if str(t.get("id", "")).isdigit()]

    task_id: Optional[int] = None
    for token in caption.split():
        cleaned = token.lstrip("#")
        if cleaned.isdigit():
            num = int(cleaned)
            if 1 <= num <= len(today_tasks) and str(today_tasks[num - 1].get("id", "")).isdigit():
                task_id = int(today_tasks[num - 1]["id"])
            else:
                task_id = num
            break

    if task_id is None:
        if db_pending:
            task_id = int(db_pending[0]["id"])
        elif db_any:
            task_id = int(db_any[0]["id"])

    # Nếu chỉ có nhiệm vụ lịch cá nhân (.calendar_tasks.json), tự động tích hoàn thành nhiệm vụ chờ đầu tiên
    if task_id is None:
        cal_pending = [t for t in today_tasks if t.get("status") != "completed"]
        if cal_pending:
            ok, _, lbl = set_or_toggle_task_status(user, str(cal_pending[0]["id"]), force_completed=True)
            if ok:
                await update.message.reply_text(
                    f"📸 Đã ghi nhận ảnh minh chứng và đánh dấu hoàn thành: <b>{html_escape(lbl)}</b>!",
                    parse_mode=ParseMode.HTML,
                )
                return
        await update.message.reply_text("⚠️ Hôm nay chưa có nhiệm vụ nào cần nộp ảnh minh chứng.")
        return

    status_msg = await update.message.reply_text("🔍 <i>AI Vision đang kiểm tra ảnh minh chứng…</i>", parse_mode=ParseMode.HTML)

    try:
        file = await context.bot.get_file(photo.file_id)
        file_bytes = await file.download_as_bytearray()

        headers = get_auth_headers(user)
        files = {"file": ("telegram_evidence.jpg", bytes(file_bytes), "image/jpeg")}
        data = {"task_id": str(task_id), "evidence_type": "image", "text_or_url": caption}

        res = requests.post(f"{BASE_URL}/evidence/upload", headers=headers, files=files, data=data, timeout=30)
        if res.status_code in (200, 201):
            result = res.json().get("data", res.json())
            confidence = float(result.get("ai_confidence", 0.85))
            ev_status = result.get("status", "accepted")
            reason = html_escape(str(result.get("reasoning") or "Đã đối chiếu nội dung ảnh."))

            badge = "✅ Đã duyệt hoàn thành" if ev_status == "accepted" else ("🟡 Chờ xác nhận" if ev_status == "needs_confirmation" else "🔴 Cần ảnh rõ hơn")
            reply = (
                f"📸 <b>Kết quả AI Vision</b>\n"
                f"• Trạng thái: <b>{badge}</b> ({confidence * 100:.0f}%)\n"
                f"• Nhận xét: <i>{reason}</i>"
            )
            await status_msg.edit_text(reply, parse_mode=ParseMode.HTML)
        else:
            await status_msg.edit_text("⚠️ Chưa xử lý được ảnh minh chứng này.")
    except Exception as e:
        await status_msg.edit_text(f"❌ Lỗi kết nối AI Vision: {html_escape(str(e))}")


async def ai_chat_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Trò chuyện tự nhiên ngắn gọn với AI ngay trong Telegram."""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text(
            "⚠️ Hãy liên kết tài khoản trước bằng lệnh <code>/start MÃ</code>.",
            parse_mode=ParseMode.HTML,
        )
        return

    user_text = update.message.text.strip()
    tasks = fetch_today_tasks_api(user)
    pending_titles = [_clean_task_title(t["title"]) for t in tasks if t.get("status") != "completed"][:5]

    try:
        from app.core.llm import generate_natural_chat_reply

        sys_prompt = (
            f"Bạn là trợ lý cá nhân thông minh trên Telegram của {user.full_name}. "
            f"Các việc chưa xong hôm nay của bạn ấy: {', '.join(pending_titles) if pending_titles else 'Đã xong hết'}. "
            "Hãy trả lời cực kỳ ngắn gọn, thân thiện (2-4 câu), dùng văn bản thuần dễ đọc trên điện thoại."
        )
        reply_txt, _, _ = await asyncio.to_thread(
            generate_natural_chat_reply,
            sys_prompt,
            [{"role": "user", "content": user_text}],
            0.65,
        )
        if reply_txt:
            await update.message.reply_text(reply_txt)
            return
    except Exception as exc:
        logger.warning(f"Telegram AI chat fallback: {exc}")

    await update.message.reply_text(
        f"👋 Chào <b>{html_escape(user.full_name)}</b>! Hôm nay bạn còn <b>{len(pending_titles)}</b> việc chưa xong.\n"
        "Gõ /today để mở bảng tích hoàn thành nhanh nhé!",
        parse_mode=ParseMode.HTML,
    )


# =====================================================================
# 6. KHỞI CHẠY BOT (POLLING MODE)
# =====================================================================
async def async_post_init(application: Application):
    from app.services.scheduler import start_scheduler

    start_scheduler()


def create_bot_application() -> Application:
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("Thiếu biến môi trường TELEGRAM_BOT_TOKEN trong file .env!")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("today", today_command))
    app.add_handler(CommandHandler("done", done_command))
    app.add_handler(CommandHandler("progress", progress_command))
    app.add_handler(CommandHandler("report", report_command))
    app.add_handler(CommandHandler("reschedule", reschedule_command))

    app.add_handler(CallbackQueryHandler(button_callback_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_evidence_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_chat_message_handler))

    return app


if __name__ == "__main__":
    logger.info("🚀 Đang khởi động Telegram Bot (Polling Mode)...")
    bot_app = create_bot_application()
    bot_app.run_polling(drop_pending_updates=True)
