import logging

from sqlalchemy import inspect, text
from sqlmodel import SQLModel, create_engine, Session, select
from app.core.config import settings

logger = logging.getLogger(__name__)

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


def _sql_type(col, dialect) -> str:
    """Biên dịch kiểu cột sang SQL. MySQL không cho VARCHAR không có độ dài nên gán mặc định 255."""
    compiled = col.type.compile(dialect=dialect)
    if dialect.name == "mysql" and compiled.upper() == "VARCHAR":
        compiled = "VARCHAR(255)"
    return compiled


def _sync_missing_columns() -> None:
    """
    Đồng bộ schema khi khởi động server.
    create_all() chỉ tạo bảng mới, không thêm cột vào bảng đã có.
    Hàm này thêm các cột (và index) có trong model nhưng còn thiếu trong DB của máy hiện tại.
    Chỉ thêm, không xóa và không đổi kiểu dữ liệu, nên an toàn với dữ liệu sẵn có.
    """
    from app import models  # noqa: F401

    dialect = engine.dialect
    preparer = dialect.identifier_preparer
    insp = inspect(engine)
    existing_tables = set(insp.get_table_names())

    with engine.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue  # bảng mới sẽ do create_all tạo

            db_cols = {c["name"] for c in insp.get_columns(table.name)}
            db_indexed_cols = {
                tuple(i["column_names"]) for i in insp.get_indexes(table.name)
            }
            tbl = preparer.quote(table.name)

            for col in table.columns:
                if col.name not in db_cols:
                    if not col.nullable and col.server_default is None:
                        logger.warning(
                            "Bỏ qua thêm cột %s.%s: NOT NULL không có giá trị mặc định.",
                            table.name, col.name,
                        )
                        continue
                    conn.execute(text(
                        f"ALTER TABLE {tbl} ADD COLUMN {preparer.quote(col.name)} {_sql_type(col, dialect)}"
                    ))
                    db_cols.add(col.name)
                    logger.info("Đã thêm cột còn thiếu: %s.%s", table.name, col.name)

                if (col.index or col.unique) and (col.name,) not in db_indexed_cols:
                    idx_name = f"ix_{table.name}_{col.name}"
                    unique = "UNIQUE " if col.unique else ""
                    conn.execute(text(
                        f"CREATE {unique}INDEX {preparer.quote(idx_name)} "
                        f"ON {tbl} ({preparer.quote(col.name)})"
                    ))
                    db_indexed_cols.add((col.name,))
                    logger.info("Đã tạo index còn thiếu: %s", idx_name)


def init_db() -> None:
    """Khởi tạo 11 bảng và seed 4 trụ cột mặc định nếu chưa tồn tại."""
    from app import models  # noqa: F401

    SQLModel.metadata.create_all(engine)
    _sync_missing_columns()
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