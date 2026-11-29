"""v1_initial_schema

Revision ID: 75cba085ba07
Revises:
Create Date: 2026-11-10 15:07:52.281514

Tạo toàn bộ 11 bảng từ app/models.py (checkfirst=True nên DB cũ đã có bảng vẫn chạy được).
Từ v3 trở đi dùng: alembic revision --autogenerate -m "..."
"""
from typing import Sequence, Union

from alembic import op
from sqlmodel import SQLModel

import app.models  # noqa: F401  nạp metadata

revision: str = "75cba085ba07"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    SQLModel.metadata.create_all(bind=op.get_bind(), checkfirst=True)


def downgrade() -> None:
    SQLModel.metadata.drop_all(bind=op.get_bind())