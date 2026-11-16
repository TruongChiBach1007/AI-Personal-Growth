import logging
from datetime import date
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session, select

from app.models import User
from app.bot import (
    fetch_today_tasks_api,
    format_today_telegram_message,
    send_telegram_message_with_retry,
    get_db_engine,
)

logger = logging.getLogger(__name__)

# Bộ nhớ đệm chống gửi trùng trong cùng 1 ngày: {(user_id, loai_tin, ngay): True}
_sent_notifications_cache: set[tuple[int, str, str]] = set()


async def send_morning_reminders():
    """
    Job buổi sáng: Gửi danh sách nhiệm vụ hôm nay (đã ghim Hard Habit lên đầu theo v2.1)
    cho toàn bộ người dùng đã liên kết Telegram.
    """
    today_str = date.today().isoformat()
    engine = get_db_engine()

    with Session(engine) as session:
        users = session.exec(select(User).where(User.telegram_chat_id.is_not(None))).all()

    for user in users:
        dedup_key = (user.id, "MORNING_TODAY", today_str)
        if dedup_key in _sent_notifications_cache:
            continue

        tasks = fetch_today_tasks_api(user)
        message_text = (
            f"🌅 *Chào buổi sáng, {user.full_name}!*\n\n"
            + format_today_telegram_message(tasks)
        )

        success = await send_telegram_message_with_retry(
            chat_id=user.telegram_chat_id,
            text=message_text,
        )
        if success:
            _sent_notifications_cache.add(dedup_key)


async def send_evening_summary():
    """
    Job buổi tối: Tổng kết ngắn gọn tiến độ ngày và nhắc các việc còn tồn.
    """
    today_str = date.today().isoformat()
    engine = get_db_engine()

    with Session(engine) as session:
        users = session.exec(select(User).where(User.telegram_chat_id.is_not(None))).all()

    for user in users:
        dedup_key = (user.id, "EVENING_SUMMARY", today_str)
        if dedup_key in _sent_notifications_cache:
            continue

        tasks = fetch_today_tasks_api(user)
        if not tasks:
            continue

        completed = [t for t in tasks if t.get("status") == "completed"]
        pending = [t for t in tasks if t.get("status") != "completed"]

        lines = [
            f"🌙 *TỔNG KẾT CUỐI NGÀY ({date.today().strftime('%d/%m')})*",
            f"✅ Đã hoàn thành: *{len(completed)}/{len(tasks)}* nhiệm vụ.\n",
        ]
        if pending:
            lines.append("⏳ *Các việc còn tồn hôm nay:*")
            for t in pending:
                tag = "🔥 [HARD HABIT]" if t.get("is_hard_habit") else "•"
                lines.append(f"  {tag} {t['title']} (ID: `{t['id']}`)")
            lines.append("\n💡 Gõ `/done <id>` nếu bạn đã làm xong, hoặc `/reschedule` để dời việc mềm sang mai.")
        else:
            lines.append("🎉 Xuất sắc! Bạn đã hoàn thành 100% kế hoạch hôm nay.")

        success = await send_telegram_message_with_retry(
            chat_id=user.telegram_chat_id,
            text="\n".join(lines),
        )
        if success:
            _sent_notifications_cache.add(dedup_key)


def start_scheduler() -> AsyncIOScheduler:
    """Khởi chạy bộ lập lịch nhắc việc tự động (7h00 sáng và 21h00 tối)"""
    scheduler = AsyncIOScheduler(timezone="Asia/Ho_Chi_Minh")
    scheduler.add_job(send_morning_reminders, "cron", hour=7, minute=0, id="morning_reminder", replace_existing=True)
    scheduler.add_job(send_evening_summary, "cron", hour=21, minute=0, id="evening_summary", replace_existing=True)
    scheduler.start()
    logger.info("⏰ APScheduler đã khởi động (Nhắc sáng 07:00, Tổng kết tối 21:00).")
    return scheduler