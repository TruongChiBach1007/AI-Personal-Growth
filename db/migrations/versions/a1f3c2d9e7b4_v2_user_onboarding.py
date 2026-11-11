"""v2_user_onboarding: thêm cột khảo sát cá nhân hóa vào bảng users

Revision ID: a1f3c2d9e7b4
Revises: 75cba085ba07
Create Date: 2026-11-11 09:00:00

Thêm các cột nghề nghiệp, mục tiêu, sở thích, tình trạng sức khỏe và cờ
onboarding_completed. Tất cả đều nullable để không ảnh hưởng tài khoản cũ.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = "a1f3c2d9e7b4"
down_revision: Union[str, Sequence[str], None] = "75cba085ba07"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("occupation", sa.String(255), nullable=True))
    op.add_column("users", sa.Column("main_goal", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("interests_json", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("health_status", sa.String(64), nullable=True))
    op.add_column("users", sa.Column("health_note", sa.Text(), nullable=True))
    op.add_column("users", sa.Column("onboarding_completed", sa.Boolean(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "onboarding_completed")
    op.drop_column("users", "health_note")
    op.drop_column("users", "health_status")
    op.drop_column("users", "interests_json")
    op.drop_column("users", "main_goal")
    op.drop_column("users", "occupation")