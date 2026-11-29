"""
Cấu hình pytest dùng chung: chạy toàn bộ test trên MySQL thật (database *_test), KHÔNG đụng database dev.

Mỗi lần chạy pytest: downgrade về base rồi upgrade head, nên đồng thời kiểm tra luôn migration.
Đổi database test bằng biến môi trường TEST_DATABASE_URL.
"""
import os

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "mysql+pymysql://root:Duy150515@localhost:3306/personal_os_test?charset=utf8mb4",
)

# Chốt an toàn: tên DB phải kết thúc bằng _test vì mỗi lần chạy sẽ xóa sạch bảng
if not (make_url(TEST_DATABASE_URL).database or "").endswith("_test"):
    raise RuntimeError("TEST_DATABASE_URL phải trỏ tới database có tên kết thúc bằng '_test'")

# Phải đặt TRƯỚC khi import app.* (settings đọc biến môi trường lúc import)
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

_alembic_cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
_alembic_cfg.set_main_option(
    "script_location", os.path.join(os.path.dirname(__file__), "..", "db", "migrations")
)
command.downgrade(_alembic_cfg, "base")
command.upgrade(_alembic_cfg, "head")