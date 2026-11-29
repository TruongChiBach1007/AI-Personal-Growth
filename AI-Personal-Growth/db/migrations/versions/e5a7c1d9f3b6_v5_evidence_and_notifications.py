"""v5_evidence_and_notifications: chống trùng ảnh phạm vi user và tối ưu bảng notifications

Revision ID: e5a7c1d9f3b6
Revises: d4f9a2b7c8e1
Create Date: 2026-11-17 12:30:00

Viết theo chuẩn idempotent: kiểm tra sự tồn tại của cột/index/constraint trước khi thêm/xóa
để tương thích tuyệt đối với chuỗi downgrade base -> upgrade head của pytest.
"""
from typing import List, Sequence, Tuple, Union

import sqlalchemy as sa
from alembic import op

revision: str = "e5a7c1d9f3b6"
down_revision: Union[str, Sequence[str], None] = "d4f9a2b7c8e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

V5_INDEXES: List[Tuple[str, str, List[str]]] = [
    ("ix_evidence_user_status", "evidence", ["user_id", "status"]),
    ("ix_notifications_status_scheduled", "notifications", ["status", "scheduled_at"]),
    (
        "ix_notifications_user_type_created",
        "notifications",
        ["user_id", "notification_type", "created_at"],
    ),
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


def _existing_unique_constraints(table_name: str) -> set:
    inspector = sa.inspect(op.get_bind())
    if table_name not in inspector.get_table_names():
        return set()
    names = {uc["name"] for uc in inspector.get_unique_constraints(table_name) if uc.get("name")}
    names.update(
        idx["name"]
        for idx in inspector.get_indexes(table_name)
        if idx.get("unique") and idx.get("name")
    )
    return names


def upgrade() -> None:
    # 1. Đảm bảo các cột mở rộng của bảng evidence luôn tồn tại
    ev_cols = _existing_columns("evidence")
    if "file_hash" not in ev_cols:
        op.add_column("evidence", sa.Column("file_hash", sa.String(length=64), nullable=True))
    if "ai_extracted_json" not in ev_cols:
        op.add_column("evidence", sa.Column("ai_extracted_json", sa.Text(), nullable=False))
    if "ai_confidence" not in ev_cols:
        op.add_column(
            "evidence", sa.Column("ai_confidence", sa.Float(), nullable=False, server_default="0")
        )
    if "status" not in ev_cols:
        op.add_column(
            "evidence",
            sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        )
    if "appeal_flag" not in ev_cols:
        op.add_column(
            "evidence", sa.Column("appeal_flag", sa.Boolean(), nullable=False, server_default="0")
        )
    if "appeal_note" not in ev_cols:
        op.add_column("evidence", sa.Column("appeal_note", sa.Text(), nullable=True))

    # 2. Đảm bảo các cột retry & dedup của bảng notifications luôn tồn tại
    notif_cols = _existing_columns("notifications")
    if "dedup_key" not in notif_cols:
        op.add_column(
            "notifications", sa.Column("dedup_key", sa.String(length=150), nullable=False)
        )
    if "status" not in notif_cols:
        op.add_column(
            "notifications",
            sa.Column("status", sa.String(length=32), nullable=False, server_default="pending"),
        )
    if "retry_count" not in notif_cols:
        op.add_column(
            "notifications",
            sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        )
    if "last_error" not in notif_cols:
        op.add_column("notifications", sa.Column("last_error", sa.Text(), nullable=True))

    # 3. Bổ sung UniqueConstraint chống trùng ảnh trên phạm vi toàn user: (user_id, file_hash)
    ev_uqs = _existing_unique_constraints("evidence")
    if "uq_evidence_user_hash" not in ev_uqs:
        op.create_unique_constraint(
            "uq_evidence_user_hash", "evidence", ["user_id", "file_hash"]
        )

    # 4. Đánh các Composite Index cho evidence & notifications
    for idx_name, table_name, columns in V5_INDEXES:
        if idx_name not in _existing_indexes(table_name):
            op.create_index(idx_name, table_name, columns, unique=False)


def downgrade() -> None:
    for idx_name, table_name, _ in reversed(V5_INDEXES):
        if idx_name in _existing_indexes(table_name):
            op.drop_index(idx_name, table_name=table_name)

    ev_uqs = _existing_unique_constraints("evidence")
    if "uq_evidence_user_hash" in ev_uqs:
        op.drop_constraint("uq_evidence_user_hash", "evidence", type_="unique")