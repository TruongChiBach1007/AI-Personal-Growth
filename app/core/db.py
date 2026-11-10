from sqlmodel import SQLModel, create_engine, Session, select
from app.core.config import settings

# Tự động nhận diện SQLite (khi dev/test nhanh) hoặc MySQL (production/local server)
if settings.DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        settings.DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
    )
else:
    engine = create_engine(
        settings.DATABASE_URL,
        echo=False,
        pool_pre_ping=True,
        pool_recycle=3600,
    )


def init_db() -> None:
    """Khởi tạo 11 bảng và seed 4 trụ cột mặc định nếu chưa tồn tại."""
    from app import models  # noqa: F401

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        existing = session.exec(select(models.Pillar)).first()
        if not existing:
            default_pillars = [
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
            session.add_all(default_pillars)
            session.commit()


def get_session():
    """Dependency cung cấp Database Session cho các FastAPI Routers."""
    with Session(engine) as session:
        yield session