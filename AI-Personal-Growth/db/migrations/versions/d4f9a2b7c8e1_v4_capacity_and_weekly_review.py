"""v4_capacity_and_weekly_review: đảm bảo cột lý do chưa hoàn thành và đánh index cho Capacity & Weekly Review

Revision ID: d4f9a2b7c8e1
Revises: c3e8b9a1d4f2
Create Date: 2026-11-16 21:00:00

Viết theo chuẩn idempotent: kiểm tra sự tồn tại của cột/index trước khi thêm/xóa
để tương thích hoàn toàn với cả DB cũ lẫn DB test dựng từ v1 (create_all).
"""
from typing import List, Sequence, Tuple, Union

import sqlalchemy as sa
from alembic import op

revision: str = "d4f9a2b7c8e1"
down_revision: Union[str, Sequence[str], None] = "c3e8b9a1d4f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Danh sách composite index phục vụ thống kê Weekly Review & Capacity Planning (Ngày 12 - 14)
V4_REVIEW_INDEXES: List[Tuple[str, str, List[str]]] = [
    ("ix_tasks_user_due_reason", "tasks", ["user_id", "due_date", "incomplete_reason_type"]),
    (
        "ix_milestones_goal_completed_deadline",
        "milestones",
        ["goal_id", "is_completed", "deadline"],
    ),
    ("ix_reviews_user_type_period", "reviews", ["user_id", "review_type", "period_start"]),
]


def _existing_columns(table_name: str) -> set:
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    return {col["name"] for col in inspector.get_columns(table_name)}


def _existing_indexes(table_name: str) -> set:
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    return {idx["name"] for idx in inspector.get_indexes(table_name)}


def upgrade() -> None:
    # 1. Đảm bảo bảng tasks có đủ 2 cột lý do chưa hoàn thành (unwilling | no_time | unable)
    task_cols = _existing_columns("tasks")
    if "incomplete_reason_type" not in task_cols:
        op.add_column(
            "tasks",
            sa.Column("incomplete_reason_type", sa.String(length=32), nullable=True),
        )
    if "incomplete_reason_note" not in task_cols:
        op.add_column(
            "tasks",
            sa.Column("incomplete_reason_note", sa.Text(), nullable=True),
        )

    # 2. Đánh các composite index phục vụ truy vấn Weekly Review & Milestone trễ hạn
    for idx_name, table_name, columns in V4_REVIEW_INDEXES:
        if idx_name not in _existing_indexes(table_name):
            op.create_index(idx_name, table_name, columns, unique=False)


def downgrade() -> None:
    for idx_name, table_name, _ in reversed(V4_REVIEW_INDEXES):
        if idx_name in _existing_indexes(table_name):
            op.drop_index(idx_name, table_name=table_name)