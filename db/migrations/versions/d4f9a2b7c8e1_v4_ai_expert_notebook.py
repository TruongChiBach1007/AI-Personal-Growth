"""v4_ai_expert_notebook: thêm bảng nguồn tài liệu NotebookLM và hội thoại Chuyên gia AI theo trụ cột

Revision ID: d4f9a2b7c8e1
Revises: c3e8b9a1d4f2
Create Date: 2026-11-27 15:30:00

Kiểm tra sự tồn tại của bảng trước khi tạo/xóa để tương thích an toàn trên cả MySQL 8 và SQLite.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from alembic import op

revision: str = "d4f9a2b7c8e1"
down_revision: Union[str, Sequence[str], None] = "c3e8b9a1d4f2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LONG_TEXT = sa.Text().with_variant(MEDIUMTEXT(), "mysql")
MYSQL_TABLE_ARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def _existing_tables() -> set:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    tables = _existing_tables()

    if "knowledge_sources" not in tables:
        op.create_table(
            "knowledge_sources",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("pillar_id", sa.Integer(), sa.ForeignKey("pillars.id", ondelete="CASCADE"), nullable=False),
            sa.Column("source_type", sa.String(32), nullable=False, server_default="pdf"),
            sa.Column("title", sa.String(300), nullable=False),
            sa.Column("source_url_or_name", sa.String(500), nullable=False, server_default=""),
            sa.Column("content_text", LONG_TEXT, nullable=True),
            sa.Column("summary", sa.Text(), nullable=True),
            sa.Column("key_points_json", sa.Text(), nullable=True),
            sa.Column("chunks_json", LONG_TEXT, nullable=True),
            sa.Column("word_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("1")),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            **MYSQL_TABLE_ARGS,
        )
        op.create_index("ix_knowledge_sources_user_id", "knowledge_sources", ["user_id"])
        op.create_index("ix_knowledge_sources_pillar_id", "knowledge_sources", ["pillar_id"])
        op.create_index("ix_knowledge_sources_user_pillar", "knowledge_sources", ["user_id", "pillar_id"])

    if "expert_chat_sessions" not in tables:
        op.create_table(
            "expert_chat_sessions",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("pillar_id", sa.Integer(), sa.ForeignKey("pillars.id", ondelete="CASCADE"), nullable=False),
            sa.Column("title", sa.String(255), nullable=False),
            sa.Column("extracted_context_json", sa.Text(), nullable=True),
            sa.Column("latest_draft_json", LONG_TEXT, nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            **MYSQL_TABLE_ARGS,
        )
        op.create_index("ix_expert_chat_sessions_user_id", "expert_chat_sessions", ["user_id"])
        op.create_index("ix_expert_chat_sessions_pillar_id", "expert_chat_sessions", ["pillar_id"])
        op.create_index("ix_expert_chat_sessions_updated_at", "expert_chat_sessions", ["updated_at"])

    if "expert_chat_messages" not in tables:
        op.create_table(
            "expert_chat_messages",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "session_id",
                sa.Integer(),
                sa.ForeignKey("expert_chat_sessions.id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("role", sa.String(20), nullable=False),
            sa.Column("content", LONG_TEXT, nullable=True),
            sa.Column("citations_json", sa.Text(), nullable=True),
            sa.Column("follow_up_questions_json", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            **MYSQL_TABLE_ARGS,
        )
        op.create_index("ix_expert_chat_messages_session_id", "expert_chat_messages", ["session_id"])
        op.create_index("ix_expert_chat_messages_created_at", "expert_chat_messages", ["created_at"])


def downgrade() -> None:
    tables = _existing_tables()
    if "expert_chat_messages" in tables:
        op.drop_table("expert_chat_messages")
    if "expert_chat_sessions" in tables:
        op.drop_table("expert_chat_sessions")
    if "knowledge_sources" in tables:
        op.drop_table("knowledge_sources")
