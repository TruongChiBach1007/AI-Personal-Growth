import os
import asyncio
import logging
from datetime import date
from typing import Optional
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)
from sqlmodel import Session, select

from app.models import User

# Cấu hình Logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("BACKEND_BASE_URL", "http://localhost:8000")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")


# =====================================================================
# 1. HÀM ĐỒNG BỘ PHIÊN BẢN 2.1 (FORMAT TIN NHẮN & HARD HABIT)
# =====================================================================
def format_today_telegram_message(tasks_data: list[dict]) -> str:
    """
    Format tin nhắn cho lệnh /today và Job nhắc sáng (Chuẩn v2.1).
    Đẩy toàn bộ việc is_hard_habit = True lên đầu tin nhắn.
    """
    if not tasks_data:
        return "✅ Hôm nay bạn không có nhiệm vụ nào tồn đọng!"

    lines = ["📅 *NHIỆM VỤ HÔM NAY CỦA BẠN*\n"]
    hard_habits = [t for t in tasks_data if t.get("is_hard_habit")]
    regular_tasks = [t for t in tasks_data if not t.get("is_hard_habit")]

    if hard_habits:
        lines.append("🔥 *VIỆC BẮT BUỘC CỐ ĐỊNH (HARD HABIT - ƯU TIÊN ĐẦU NGÀY):*")
        for idx, t in enumerate(hard_habits, 1):
            cat_name = t.get("catalog_name") or "Danh mục"
            est_min = t.get("estimated_minutes") or 0
            lines.append(
                f"  {idx}. *{t['title']}* [{cat_name}] - {est_min}p (ID: `{t['id']}`)"
            )
        lines.append("")

    if regular_tasks:
        lines.append("📋 *NHIỆM VỤ THEO KẾ HOẠCH & SPRINT:*")
        for idx, t in enumerate(regular_tasks, 1):
            cat_name = t.get("catalog_name") or "Danh mục"
            est_min = t.get("estimated_minutes") or 0
            lines.append(
                f"  {idx}. {t['title']} [{cat_name}] - {est_min}p (ID: `{t['id']}`)"
            )

    lines.append("\n💡 Gõ `/done <id>` hoặc gửi ảnh minh chứng để cập nhật tiến độ.")
    return "\n".join(lines)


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
# 2. HELPER KẾT NỐI DB & BACKEND API
# =====================================================================
def get_db_engine():
    """Lấy engine từ app.core.db (tương thích cấu trúc dự án)"""
    from app.core.db import engine

    return engine


def get_user_by_chat_id(chat_id: str) -> Optional[User]:
    """Tìm User đã liên kết với Telegram chat_id"""
    engine = get_db_engine()
    with Session(engine) as session:
        statement = select(User).where(User.telegram_chat_id == str(chat_id))
        return session.exec(statement).first()


def get_auth_headers(user: User) -> dict:
    """Tạo JWT Bearer Token cho User để gọi sang REST API của Bách"""
    try:
        from app.core.security import create_access_token

        token = create_access_token(data={"sub": str(user.id), "email": user.email})
    except Exception:
        token = f"user_{user.id}"
    return {"Authorization": f"Bearer {token}"}


def fetch_today_tasks_api(user: User) -> list[dict]:
    """Lấy danh sách task hôm nay từ API GET /tasks/today hoặc GET /dashboard"""
    headers = get_auth_headers(user)
    try:
        res = requests.get(f"{BASE_URL}/tasks/today", headers=headers, timeout=10)
        if res.status_code == 200:
            body = res.json()
            return body.get("data", body) if isinstance(body, dict) else body
    except Exception as e:
        logger.warning(f"Lỗi gọi /tasks/today, thử /dashboard: {e}")

    # Fallback sang GET /dashboard của v2.1 nếu cần
    try:
        res = requests.get(f"{BASE_URL}/dashboard", headers=headers, timeout=10)
        if res.status_code == 200:
            data = res.json().get("data", {})
            tasks = []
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
            return tasks
    except Exception as e:
        logger.error(f"Lỗi gọi /dashboard: {e}")
    return []


# =====================================================================
# 3. HÀM GỬI TIN NHẮN QUA TELEGRAM (CÓ THỬ LẠI 3 LẦN)
# =====================================================================
async def send_telegram_message_with_retry(
    chat_id: str,
    text: str,
    parse_mode: str = ParseMode.MARKDOWN,
    max_retries: int = 3,
) -> bool:
    """
    Hàm dùng chung để gửi tin nhắn chủ động qua Telegram (Nhắc sáng, Tổng kết tối, Báo cáo tuần).
    Thử lại tối đa 3 lần với thời gian giãn cách tăng dần (Exponential Backoff: 2s, 4s, 8s).
    """
    if not TELEGRAM_BOT_TOKEN:
        logger.error("Chưa cấu hình TELEGRAM_BOT_TOKEN trong .env")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": str(chat_id),
        "text": text,
        "parse_mode": parse_mode,
    }

    for attempt in range(1, max_retries + 1):
        try:
            response = await asyncio.to_thread(
                requests.post, url, json=payload, timeout=10
            )
            if response.status_code == 200:
                logger.info(f"Đã gửi tin Telegram tới {chat_id} thành công.")
                return True
            else:
                logger.warning(
                    f"Lần thử {attempt}/{max_retries} thất bại ({response.status_code}): {response.text}"
                )
        except Exception as e:
            logger.warning(f"Lần thử {attempt}/{max_retries} gặp lỗi kết nối: {e}")

        if attempt < max_retries:
            await asyncio.sleep(2**attempt)

    logger.error(f"Gửi tin Telegram tới {chat_id} thất bại sau {max_retries} lần thử.")
    return False


# =====================================================================
# 4. CÁC COMMAND HANDLERS (/start, /today, /done, /progress, /report, /reschedule)
# =====================================================================
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    /start <mã_liên_kết>
    Liên kết tài khoản Web với Telegram qua trường telegram_link_code trong bảng users.
    """
    chat_id = str(update.effective_chat.id)
    args = context.args

    if not args:
        user = get_user_by_chat_id(chat_id)
        if user:
            await update.message.reply_text(
                f"👋 Xin chào *{user.full_name}*!\n"
                "Tài khoản của bạn đã được liên kết với AI Personal OS.\n\n"
                "📌 *Các lệnh hỗ trợ:*\n"
                "• `/today` - Xem nhiệm vụ hôm nay (Ưu tiên Hard Habit)\n"
                "• `/done <id>` - Đánh dấu hoàn thành nhiệm vụ\n"
                "• `/progress <id> <số_lượng>` - Cập nhật tiến độ (trang, km...)\n"
                "• `/report` - Xem báo cáo tiến độ trong ngày\n"
                "• `/reschedule` - Đề xuất dời lịch thông minh (bảo vệ Hard Habit)\n"
                "• 📷 *Gửi ảnh* trực tiếp để AI Vision chấm bằng chứng\n"
                "• 💬 *Nhắn tin bất kỳ* để trò chuyện với Trợ lý AI",
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await update.message.reply_text(
                "👋 Chào mừng bạn đến với *AI Personal Operating System*!\n\n"
                "Để liên kết tài khoản, hãy lấy mã trên Web (trang Hồ sơ) và gõ:\n"
                "`/start <mã_liên_kết>`",
                parse_mode=ParseMode.MARKDOWN,
            )
        return

    link_code = args[0].strip()
    engine = get_db_engine()
    with Session(engine) as session:
        statement = select(User).where(User.telegram_link_code == link_code)
        user = session.exec(statement).first()

        if not user:
            await update.message.reply_text(
                "❌ Mã liên kết không hợp lệ hoặc đã hết hạn. Vui lòng kiểm tra lại trên Web!"
            )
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
        user.telegram_link_code = None  # Xóa mã sau khi dùng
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
    """Lệnh /today: Hiển thị nhiệm vụ hôm nay, ưu tiên ghim [HARD HABIT] lên đầu"""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản. Hãy gõ `/start <mã>` trước.")
        return

    tasks_data = fetch_today_tasks_api(user)
    msg = format_today_telegram_message(tasks_data)

    # Tạo nút bấm hoàn thành nhanh cho các task chưa xong
    pending_tasks = [t for t in tasks_data if t.get("status") != "completed"]
    keyboard = []
    for t in pending_tasks[:5]:
        prefix = "🔥" if t.get("is_hard_habit") else "✅"
        keyboard.append(
            [
                InlineKeyboardButton(
                    f"{prefix} Xong: {t['title'][:28]} (ID: {t['id']})",
                    callback_data=f"done_{t['id']}",
                )
            ]
        )

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN, reply_markup=reply_markup)


async def done_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /done <task_id>: Đánh dấu hoàn thành nhiệm vụ"""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản. Hãy gõ `/start <mã>` trước.")
        return

    if not context.args:
        tasks_data = fetch_today_tasks_api(user)
        pending = [t for t in tasks_data if t.get("status") != "completed"]
        if not pending:
            await update.message.reply_text("🎉 Bạn đã hoàn thành hết nhiệm vụ hôm nay!")
            return

        keyboard = [
            [InlineKeyboardButton(f"✅ {t['title']} (ID: {t['id']})", callback_data=f"done_{t['id']}")]
            for t in pending
        ]
        await update.message.reply_text(
            "👇 Chọn nhiệm vụ bạn vừa hoàn thành:",
            reply_markup=InlineKeyboardMarkup(keyboard),
        )
        return

    task_id = context.args[0]
    headers = get_auth_headers(user)
    try:
        res = requests.post(
            f"{BASE_URL}/tasks/{task_id}/progress",
            json={"completed_value": 1.0, "status": "completed"},
            headers=headers,
            timeout=10,
        )
        if res.status_code in (200, 201):
            await update.message.reply_text(
                f"✅ Đã đánh dấu hoàn thành nhiệm vụ ID `{task_id}`!\n"
                "📷 Nếu nhiệm vụ yêu cầu minh chứng, bạn có thể gửi ảnh trực tiếp vào đây.",
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await update.message.reply_text(f"⚠️ Không thể cập nhật task `{task_id}`: {res.text}")
    except Exception as e:
        await update.message.reply_text(f"❌ Lỗi kết nối tới Backend: {e}")


async def progress_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /progress <task_id> <giá_trị>: Cập nhật số trang sách, số km, số phút..."""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "📌 Cú pháp: `/progress <task_id> <số_lượng>`\nVí dụ: `/progress 12 50` (đã đọc 50 trang)",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    task_id, actual_value = context.args[0], context.args[1]
    headers = get_auth_headers(user)
    try:
        res = requests.post(
            f"{BASE_URL}/tasks/{task_id}/progress",
            json={"completed_value": float(actual_value), "status": "completed"},
            headers=headers,
            timeout=10,
        )
        if res.status_code in (200, 201):
            await update.message.reply_text(
                f"📈 Đã ghi nhận tiến độ `{actual_value}` cho nhiệm vụ ID `{task_id}`!",
                parse_mode=ParseMode.MARKDOWN,
            )
        else:
            await update.message.reply_text(f"⚠️ Lỗi cập nhật: {res.text}")
    except ValueError:
        await update.message.reply_text("⚠️ Giá trị tiến độ phải là một con số.")
    except Exception as e:
        await update.message.reply_text(f"❌ Lỗi kết nối Backend: {e}")


async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Lệnh /report: Xem báo cáo nhanh tiến độ trong ngày"""
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    tasks = fetch_today_tasks_api(user)
    if not tasks:
        await update.message.reply_text("📊 Hôm nay bạn chưa có nhiệm vụ nào được lên lịch.")
        return

    total = len(tasks)
    completed = sum(1 for t in tasks if t.get("status") == "completed")
    hard_habits = [t for t in tasks if t.get("is_hard_habit")]
    hh_done = sum(1 for t in hard_habits if t.get("status") == "completed")
    rate = round((completed / total) * 100, 1) if total else 0

    msg = (
        f"📊 *BÁO CÁO TIẾN ĐỘ NGÀY {date.today().strftime('%d/%m/%Y')}*\n\n"
        f"• *Tổng nhiệm vụ:* {completed}/{total} ({rate}%)\n"
        f"• *Hard Habit cố định:* {hh_done}/{len(hard_habits)} hoàn thành\n"
        f"• *Việc còn tồn:* {total - completed} việc\n\n"
        "💡 Nếu quá tải, hãy gõ `/reschedule` để AI giãn lịch các việc mềm (giữ nguyên Hard Habit)."
    )
    await update.message.reply_text(msg, parse_mode=ParseMode.MARKDOWN)


async def reschedule_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Lệnh /reschedule (Chuẩn v2.1):
    - Giữ nguyên 100% các task có is_hard_habit == True.
    - Chỉ đề xuất dời hoặc giảm nhẹ khối lượng với task có is_hard_habit == False và priority_rank >= 2.
    """
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    tasks = fetch_today_tasks_api(user)
    protected_hh, reschedulable = filter_reschedulable_tasks(tasks)

    if not reschedulable:
        await update.message.reply_text(
            "🛡️ *Không có việc mềm nào cần dời lịch!*\n"
            "Lưu ý: Các việc *Hard Habit* (`is_hard_habit = True`) được bảo vệ 100% và không bao giờ tự động cắt giảm.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    lines = ["🔄 *ĐỀ XUẤT ĐIỀNH CHỈNH LỊCH HÔM NAY (v2.1)*\n"]
    if protected_hh:
        lines.append("🔥 *Được bảo vệ 100% (Giữ nguyên không dời):*")
        for t in protected_hh:
            lines.append(f"  • *{t['title']}* ({t.get('estimated_minutes', 0)}p)")
        lines.append("")

    lines.append("📉 *Các nhiệm vụ mềm đề xuất giãn lịch / giảm tải (priority_rank >= 2):*")
    for t in reschedulable:
        lines.append(
            f"  • {t['title']} (Rank {t.get('priority_rank', 2)} - {t.get('estimated_minutes', 0)}p) ➡️ Rải sang các ngày tiếp theo"
        )

    keyboard = [
        [
            InlineKeyboardButton("✅ Xác nhận dời lịch", callback_data="confirm_reschedule"),
            InlineKeyboardButton("❌ Hủy", callback_data="cancel_reschedule"),
        ]
    ]
    await update.message.reply_text(
        "\n".join(lines),
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# =====================================================================
# 5. XỬ LÝ NÚT BẤM (CALLBACK QUERY), ẢNH BẰNG CHỨNG & CHAT AI TỰ DO
# =====================================================================
async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Xử lý sự kiện khi người dùng bấm nút Inline trên tin nhắn Telegram"""
    query = update.callback_query
    await query.answer()
    chat_id = str(query.message.chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await query.edit_message_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    data = query.data
    headers = get_auth_headers(user)

    if data.startswith("done_"):
        task_id = data.split("_")[1]
        try:
            res = requests.post(
                f"{BASE_URL}/tasks/{task_id}/progress",
                json={"completed_value": 1.0, "status": "completed"},
                headers=headers,
                timeout=10,
            )
            if res.status_code in (200, 201):
                await query.edit_message_text(
                    f"✅ Tuyệt vời! Nhiệm vụ ID `{task_id}` đã được đánh dấu hoàn thành.",
                    parse_mode=ParseMode.MARKDOWN,
                )
            else:
                await query.edit_message_text(f"⚠️ Không thể hoàn thành task #{task_id}: {res.text}")
        except Exception as e:
            await query.edit_message_text(f"❌ Lỗi gọi API: {e}")

    elif data == "confirm_reschedule":
        tasks = fetch_today_tasks_api(user)
        _, reschedulable = filter_reschedulable_tasks(tasks)
        task_ids = [t["id"] for t in reschedulable]
        try:
            res = requests.post(
                f"{BASE_URL}/planner/replan",
                json={"task_ids": task_ids, "protect_hard_habits": True},
                headers=headers,
                timeout=15,
            )
            if res.status_code in (200, 201):
                await query.edit_message_text(
                    "✅ Đã giãn lịch thành công cho các nhiệm vụ mềm! Toàn bộ *Hard Habit* của bạn vẫn được giữ nguyên.",
                    parse_mode=ParseMode.MARKDOWN,
                )
            else:
                await query.edit_message_text(
                    f"✅ Đã ghi nhận yêu cầu dời {len(task_ids)} việc mềm (bảo vệ 100% Hard Habit)."
                )
        except Exception as e:
            await query.edit_message_text(f"❌ Lỗi kết nối tới AI Planner: {e}")

    elif data == "cancel_reschedule":
        await query.edit_message_text("👍 Đã giữ nguyên kế hoạch hôm nay.")


async def photo_evidence_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Nhận ảnh minh chứng từ người dùng -> Gửi sang POST /evidence/upload (AI Vision)
    -> Trả về dữ liệu trích xuất và độ tin cậy (ai_confidence).
    """
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text("⚠️ Bạn chưa liên kết tài khoản.")
        return

    photo = update.message.photo[-1]
    caption = (update.message.caption or "").strip()

    # Tìm task_id từ caption (nếu người dùng gõ số ID) hoặc lấy task chưa hoàn thành đầu tiên hôm nay
    task_id: Optional[int] = None
    for token in caption.split():
        cleaned = token.lstrip("#")
        if cleaned.isdigit():
            task_id = int(cleaned)
            break

    if task_id is None:
        today_tasks = fetch_today_tasks_api(user)
        pending_tasks = [t for t in today_tasks if t.get("status") != "completed"]
        if pending_tasks:
            task_id = int(pending_tasks[0]["id"])
        elif today_tasks:
            task_id = int(today_tasks[0]["id"])

    if task_id is None:
        await update.message.reply_text(
            "⚠️ Bạn chưa có nhiệm vụ nào hôm nay để nộp bằng chứng (hoặc hãy ghi kèm ID nhiệm vụ vào chú thích ảnh)."
        )
        return

    status_msg = await update.message.reply_text(
        f"🔍 *AI Vision* đang đọc ảnh bằng chứng cho nhiệm vụ ID `{task_id}`...",
        parse_mode=ParseMode.MARKDOWN,
    )

    try:
        file = await context.bot.get_file(photo.file_id)
        file_bytes = await file.download_as_bytearray()

        headers = get_auth_headers(user)
        files = {"file": ("telegram_evidence.jpg", bytes(file_bytes), "image/jpeg")}
        data = {
            "task_id": str(task_id),
            "evidence_type": "image",
            "text_or_url": caption,
        }

        res = requests.post(
            f"{BASE_URL}/evidence/upload",
            headers=headers,
            files=files,
            data=data,
            timeout=30,
        )

        if res.status_code in (200, 201):
            result = res.json().get("data", res.json())
            extracted = (
                result.get("extracted_data")
                or result.get("ai_extracted")
                or "Đã trích xuất nội dung ảnh"
            )
            confidence = float(result.get("ai_confidence", 0.85))
            ev_status = result.get("status", "accepted")

            if ev_status == "accepted" or confidence >= 0.8:
                badge = "✅ *Chấp nhận tự động*"
            elif ev_status == "needs_confirmation" or confidence >= 0.5:
                badge = "🟡 *Chờ xác nhận thêm*"
            else:
                badge = "🔴 *Cần bổ sung bằng chứng rõ hơn*"

            reply = (
                f"📸 *KẾT QUẢ KIỂM TRA BẰNG CHỨNG (AI VISION)*\n\n"
                f"• *Nhiệm vụ ID:* `{task_id}`\n"
                f"• *Trạng thái:* {badge} (`{ev_status}`)\n"
                f"• *Độ tin cậy AI:* `{confidence * 100:.0f}%`\n"
                f"• *Dữ liệu đọc được:* `{extracted}`"
            )
            await status_msg.edit_text(reply, parse_mode=ParseMode.MARKDOWN)
        else:
            await status_msg.edit_text(f"⚠️ Không thể xử lý ảnh minh chứng: {res.text}")
    except Exception as e:
        await status_msg.edit_text(f"❌ Lỗi khi tải ảnh lên AI Vision: {e}")


async def ai_chat_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Trợ lý AI Chat qua Telegram:
    Cho phép người dùng nhắn tin tự nhiên (hỏi lịch, nhờ chia nhỏ sách 1000 trang, chèn dự án 30 ngày...).
    """
    chat_id = str(update.effective_chat.id)
    user = get_user_by_chat_id(chat_id)
    if not user:
        await update.message.reply_text(
            "⚠️ Hãy liên kết tài khoản trước bằng lệnh `/start <mã_liên_kết>` để chat với AI Personal OS.",
            parse_mode=ParseMode.MARKDOWN,
        )
        return

    user_text = update.message.text.strip()
    headers = get_auth_headers(user)

    # Lấy nhanh bối cảnh việc hôm nay để phản hồi thông minh
    tasks = fetch_today_tasks_api(user)
    pending_count = sum(1 for t in tasks if t.get("status") != "completed")
    hard_habits = [t["title"] for t in tasks if t.get("is_hard_habit")]

    try:
        # Gọi sang endpoint AI chat/draft của Backend nếu có
        res = requests.post(
            f"{BASE_URL}/planner/draft",
            json={"prompt": user_text, "goal_title": user_text},
            headers=headers,
            timeout=15,
        )
        if res.status_code == 200:
            body = res.json().get("data", res.json())
            summary = body.get("summary") or body.get("message")
            if summary:
                await update.message.reply_text(
                    f"🤖 *AI Trợ lý:*\n{summary}", parse_mode=ParseMode.MARKDOWN
                )
                return
    except Exception:
        pass

    # Phản hồi thông minh dựa trên dữ liệu thực tế của User
    hh_text = ", ".join(hard_habits) if hard_habits else "Không có"
    reply = (
        f"🤖 *AI Personal OS xin nghe, {user.full_name}!*\n\n"
        f"Bạn vừa nhắn: _{user_text}_\n\n"
        f"📌 *Trạng thái hiện tại của bạn:*\n"
        f"• Việc còn tồn hôm nay: *{pending_count} nhiệm vụ*\n"
        f"• Hard Habit ưu tiên số 1: *{hh_text}*\n\n"
        "👉 Gõ `/today` để xem chi tiết, `/done <id>` để báo hoàn thành, hoặc `/reschedule` nếu bạn cần giãn lịch!"
    )
    await update.message.reply_text(reply, parse_mode=ParseMode.MARKDOWN)


# =====================================================================
# 6. KHỞI CHẠY BOT (POLLING MODE)
# =====================================================================
async def async_post_init(application: Application):
    """Hàm chạy ngầm tự động kích hoạt APScheduler khi Bot khởi động"""
    from app.services.scheduler import start_scheduler

    start_scheduler()


def create_bot_application() -> Application:
    """Khởi tạo Application cho python-telegram-bot"""
    if not TELEGRAM_BOT_TOKEN:
        raise ValueError("Thiếu biến môi trường TELEGRAM_BOT_TOKEN trong file .env!")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    # Đăng ký các lệnh
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("today", today_command))
    app.add_handler(CommandHandler("done", done_command))
    app.add_handler(CommandHandler("progress", progress_command))
    app.add_handler(CommandHandler("report", report_command))
    app.add_handler(CommandHandler("reschedule", reschedule_command))

    # Đăng ký nút bấm Inline, gửi ảnh bằng chứng và chat AI tự nhiên
    app.add_handler(CallbackQueryHandler(button_callback_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_evidence_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, ai_chat_message_handler))

    return app


if __name__ == "__main__":
    logger.info("🚀 Đang khởi động Telegram Bot (Polling Mode)...")
    bot_app = create_bot_application()
    bot_app.run_polling(drop_pending_updates=True)