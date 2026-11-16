"""v2_user_onboarding: thêm cột khảo sát cá nhân hóa vào bảng users

Revision ID: a1f3c2d9e7b4
Revises: 75cba085ba07
Create Date: 2026-11-11 09:00:00

Chỉ thêm cột nếu chưa tồn tại (DB mới dựng từ v1 đã có sẵn các cột này).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "a1f3c2d9e7b4"
down_revision: Union[str, Sequence[str], None] = "75cba085ba07"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

NEW_COLS = [
    ("occupation", sa.String(255)),
    ("main_goal", sa.Text()),
    ("interests_json", sa.Text()),
    ("health_status", sa.String(64)),
    ("health_note", sa.Text()),
    ("onboarding_completed", sa.Boolean()),
]


def _existing_cols() -> set:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_columns("users")}


def upgrade() -> None:
    existing = _existing_cols()
    for name, typ in NEW_COLS:
        if name not in existing:
            op.add_column("users", sa.Column(name, typ, nullable=True))


def downgrade() -> None:
    existing = _existing_cols()
    for name, _ in reversed(NEW_COLS):
        if name in existing:
            op.drop_column("users", name)