"""v3_performance_indexes: đánh composite index tối ưu truy vấn Dashboard, CTE & Progress

Revision ID: c3e8b9a1d4f2
Revises: a1f3c2d9e7b4
Create Date: 2026-11-16 20:00:00

Kiểm tra index tồn tại trước khi tạo/xóa để tương thích hoàn toàn với cả DB cũ
lẫn DB test dựng mới từ v1 (create_all).
"""
from typing import List, Sequence, Tuple, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3e8b9a1d4f2"
down_revision: Union[str, Sequence[str], None] = "a1f3c2d9e7b4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Danh sách (index_name, table_name, columns)
COMPOSITE_INDEXES: List[Tuple[str, str, List[str]]] = [
    ("ix_goals_user_parent", "goals", ["user_id", "parent_id"]),
    ("ix_goals_user_level", "goals", ["user_id", "level"]),
    ("ix_goals_user_pillar", "goals", ["user_id", "pillar_id"]),
    (
        "ix_tasks_user_due_priority",
        "tasks",
        ["user_id", "due_date", "is_hard_habit", "priority_rank"],
    ),
    ("ix_tasks_user_due_status", "tasks", ["user_id", "due_date", "status"]),
    ("ix_tasks_goal_due", "tasks", ["goal_id", "due_date"]),
    ("ix_progress_goal_created", "progress", ["goal_id", "created_at"]),
]


def _existing_indexes(table_name: str) -> set:
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    return {idx["name"] for idx in inspector.get_indexes(table_name)}


def upgrade() -> None:
    for idx_name, table_name, columns in COMPOSITE_INDEXES:
        if idx_name not in _existing_indexes(table_name):
            op.create_index(idx_name, table_name, columns, unique=False)


def downgrade() -> None:
    for idx_name, table_name, _ in reversed(COMPOSITE_INDEXES):
        if idx_name in _existing_indexes(table_name):
            op.drop_index(idx_name, table_name=table_name)