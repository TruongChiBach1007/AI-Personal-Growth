import logging

from sqlalchemy import event, inspect
from sqlmodel import SQLModel, Session, create_engine, select

from app.core.config import settings

logger = logging.getLogger(__name__)

# MySQL 8 (InnoDB, utf8mb4) là DB chính thức của dự án. SQLite chỉ để chạy thử nhanh khi chưa cài MySQL.
IS_MYSQL = settings.DATABASE_URL.startswith("mysql")

if IS_MYSQL:
    engine = create_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_pre_ping=True,   # tự kiểm tra kết nối trước khi dùng (tránh 'MySQL server has gone away')
        pool_recycle=3600,    # tái tạo kết nối sau 1 giờ (MySQL đóng kết nối nhàn rỗi theo wait_timeout)
    )
else:
    logger.warning(
        "Đang dùng %s: CHỈ để chạy thử nhanh. Test chính thức/demo phải chạy trên MySQL "
        "(mysql+pymysql://user:pass@localhost:3306/personal_os?charset=utf8mb4).",
        settings.DATABASE_URL.split(":", 1)[0],
    )
    engine = create_engine(
        settings.DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fk(dbapi_conn, _record):
        # SQLite mặc định KHÔNG thực thi FK/ON DELETE; bật để gần với hành vi MySQL
        dbapi_conn.execute("PRAGMA foreign_keys=ON")


def init_db() -> None:
    """
    Seed 4 trụ cột mặc định nếu chưa có.
    - MySQL: schema do Alembic quản lý, KHÔNG tạo/sửa bảng ở đây. Chạy `alembic upgrade head` trước.
    - SQLite (chạy thử): tự tạo bảng bằng create_all cho tiện.
    """
    from app import models

    existing_tables = set(inspect(engine).get_table_names())
    if "pillars" not in existing_tables:
        if IS_MYSQL:
            raise RuntimeError("Database chưa có bảng. Chạy `alembic upgrade head` trước khi khởi động.")
        SQLModel.metadata.create_all(engine)
    else:
        # Đảm bảo các bảng mở rộng mới (Notebook Sources, Expert Chat) luôn sẵn sàng kể cả trên DB cũ
        SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        if session.exec(select(models.Pillar)).first():
            return
        session.add_all(
            [
                models.Pillar(
                    id=1,
                    code="finance",
                    name="Tài chính & Sự nghiệp",
                    description="Nghề nghiệp, thu nhập, kinh doanh, đầu tư",
                ),
                models.Pillar(
                    id=2,
                    code="intellect",
                    name="Trí tuệ & Tri thức",
                    description="Đọc sách, tư duy, học tập, kỹ năng",
                ),
                models.Pillar(
                    id=3,
                    code="health",
                    name="Sức khỏe",
                    description="Thể chất, tinh thần, dinh dưỡng, nghỉ ngơi",
                ),
                models.Pillar(
                    id=4,
                    code="family",
                    name="Gia đình & Quan hệ",
                    description="Gia đình, tình yêu, bạn bè, kết nối",
                ),
            ]
        )
        session.commit()


def get_session():
    """Dependency cung cấp Database Session cho các FastAPI Routers."""
    with Session(engine) as session:
        yield session