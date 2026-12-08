import logging
from datetime import date
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlmodel import Session, select

from html import escape as html_escape

from app import crud
from app.models import User
from app.bot import (
    _clean_task_title,
    build_today_checklist_keyboard,
    fetch_today_tasks_api,
    format_today_telegram_message,
    send_telegram_message_with_retry,
    get_db_engine,
)

logger = logging.getLogger(__name__)

_sent_notifications_cache: set[tuple[int, str, str]] = set()
MAX_NOTIFICATION_RETRIES = 3


async def _dispatch_and_record_notification(
    session: Session,
    *,
    user: User,
    notification_type: str,
    dedup_key: str,
    message_text: str,
    cache_tuple: tuple[int, str, str],
    reply_markup: dict | None = None,
) -> bool:
    """
    Đăng ký thông báo vào bảng `notifications` với khóa chống trùng `dedup_key`.
    Khi nhiều máy cùng nối vào chung TiDB Cloud, máy nào tạo bản ghi trước (`created=True`)
    sẽ thực hiện gửi tin, các máy đến sau sẽ tự động nhường để không gửi trùng.
    """
    notif, created = crud.notification.enqueue_if_not_exists(
        session,
        user_id=user.id,
        notification_type=notification_type,
        dedup_key=dedup_key,
        message_text=message_text,
    )

    if notif.status == "sent":
        _sent_notifications_cache.add(cache_tuple)
        return True
    if notif.status == "failed" or notif.retry_count >= MAX_NOTIFICATION_RETRIES:
        return False
    if not created and notif.retry_count == 0:
        return False

    success = await send_telegram_message_with_retry(
        chat_id=user.telegram_chat_id,
        text=notif.message_text,
        reply_markup=reply_markup,
    )
    if success:
        crud.notification.mark_sent(session, notif.id)
        _sent_notifications_cache.add(cache_tuple)
        return True

    crud.notification.record_failed_attempt(
        session,
        notif.id,
        error_message="Gửi Telegram thất bại sau khi thử lại",
        max_retries=MAX_NOTIFICATION_RETRIES,
    )
    return False


async def send_morning_reminders():
    """
    Job buổi sáng: Gửi danh sách nhiệm vụ hôm nay (ghim Hard Habit lên đầu)
    và lưu trạng thái chống gửi trùng vào bảng `notifications`.
    """
    today_str = date.today().isoformat()
    engine = get_db_engine()

    with Session(engine) as session:
        users = session.exec(select(User).where(User.telegram_chat_id.is_not(None))).all()
        for user in users:
            if user.id is None:
                continue
            cache_tuple = (user.id, "MORNING_TODAY", today_str)
            dedup_key = f"morning_digest:{user.id}:{today_str}"

            existing = crud.notification.get_by_dedup_key(session, dedup_key)
            if existing and existing.status == "sent":
                _sent_notifications_cache.add(cache_tuple)
                continue

            tasks = fetch_today_tasks_api(user)
            message_text = (
                f"🌅 <b>Chào buổi sáng, {html_escape(user.full_name)}!</b>\n\n"
                + format_today_telegram_message(tasks)
            )
            kb = build_today_checklist_keyboard(tasks, page=0)
            await _dispatch_and_record_notification(
                session,
                user=user,
                notification_type="morning_digest",
                dedup_key=dedup_key,
                message_text=message_text,
                cache_tuple=cache_tuple,
                reply_markup=kb.to_dict() if kb else None,
            )


async def send_evening_summary():
    """
    Job buổi tối: Tổng kết ngắn gọn tiến độ ngày, nhắc việc còn tồn
    và lưu trạng thái chống gửi trùng vào bảng `notifications`.
    """
    today_str = date.today().isoformat()
    engine = get_db_engine()

    with Session(engine) as session:
        users = session.exec(select(User).where(User.telegram_chat_id.is_not(None))).all()
        for user in users:
            if user.id is None:
                continue
            cache_tuple = (user.id, "EVENING_SUMMARY", today_str)
            dedup_key = f"evening_summary:{user.id}:{today_str}"

            existing = crud.notification.get_by_dedup_key(session, dedup_key)
            if existing and existing.status == "sent":
                _sent_notifications_cache.add(cache_tuple)
                continue

            tasks = fetch_today_tasks_api(user)
            if not tasks:
                continue

            completed = [t for t in tasks if t.get("status") == "completed"]
            pending = [t for t in tasks if t.get("status") != "completed"]

            lines = [
                f"🌙 <b>Tổng kết cuối ngày ({date.today().strftime('%d/%m')})</b>",
                f"✅ Đã hoàn thành: <b>{len(completed)}/{len(tasks)}</b> nhiệm vụ.\n",
            ]
            if pending:
                lines.append("⏳ <b>Việc còn lại hôm nay:</b>")
                for t in pending[:8]:
                    tag = "🔥" if t.get("is_hard_habit") else "•"
                    lines.append(f"  {tag} {html_escape(_clean_task_title(t['title']))}")
                lines.append("\n<i>Gõ /today để tích nhanh hoặc /reschedule để dời việc mềm sang mai.</i>")
            else:
                lines.append("🎉 <b>Xuất sắc! Bạn đã hoàn thành 100% kế hoạch hôm nay.</b>")

            await _dispatch_and_record_notification(
                session,
                user=user,
                notification_type="evening_summary",
                dedup_key=dedup_key,
                message_text="\n".join(lines),
                cache_tuple=cache_tuple,
            )


async def retry_pending_notifications():
    """
    Job quét hàng đợi `notifications` trong DB để thử gửi lại các thông báo đang `pending`
    nhưng chưa vượt quá `MAX_NOTIFICATION_RETRIES` (3 lần).
    """
    engine = get_db_engine()
    with Session(engine) as session:
        retryable_list = crud.notification.get_retryable_pending(
            session, max_retries=MAX_NOTIFICATION_RETRIES
        )
        for notif in retryable_list:
            user = session.get(User, notif.user_id)
            if not user or not user.telegram_chat_id:
                crud.notification.record_failed_attempt(
                    session,
                    notif.id,
                    error_message="User chưa liên kết telegram_chat_id",
                    max_retries=MAX_NOTIFICATION_RETRIES,
                )
                continue

            success = await send_telegram_message_with_retry(
                chat_id=user.telegram_chat_id,
                text=notif.message_text,
                max_retries=1,
            )
            if success:
                crud.notification.mark_sent(session, notif.id)
            else:
                crud.notification.record_failed_attempt(
                    session,
                    notif.id,
                    error_message="Thử gửi lại Telegram thất bại",
                    max_retries=MAX_NOTIFICATION_RETRIES,
                )


def start_scheduler() -> AsyncIOScheduler:
    """Khởi chạy bộ lập lịch nhắc việc tự động (7h00 sáng, 21h00 tối và quét retry mỗi 15 phút)"""
    scheduler = AsyncIOScheduler(timezone="Asia/Ho_Chi_Minh")
    scheduler.add_job(
        send_morning_reminders,
        "cron",
        hour=7,
        minute=0,
        id="morning_reminder",
        replace_existing=True,
    )
    scheduler.add_job(
        send_evening_summary,
        "cron",
        hour=21,
        minute=0,
        id="evening_summary",
        replace_existing=True,
    )
    scheduler.add_job(
        retry_pending_notifications,
        "interval",
        minutes=15,
        id="retry_pending_notifications",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("⏰ APScheduler đã khởi động (Nhắc sáng 07:00, Tổng kết tối 21:00, Retry 15p/lần).")
    return scheduler