"""v1_initial_schema (baseline)

Revision ID: 75cba085ba07
Revises:
Create Date: 2026-11-10 15:07:52.281514

Baseline: không thay đổi gì trong DB.
Schema ban đầu được tạo bởi SQLModel.metadata.create_all() (xem app/core/db.py).
File này chỉ đánh dấu điểm xuất phát của lịch sử migration để v2 có thể nối tiếp.
"""
from typing import Sequence, Union


# revision identifiers, used by Alembic.
revision: str = '75cba085ba07'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Baseline: không làm gì."""
    pass


def downgrade() -> None:
    """Baseline: không thể hạ xuống trước điểm xuất phát."""
    pass