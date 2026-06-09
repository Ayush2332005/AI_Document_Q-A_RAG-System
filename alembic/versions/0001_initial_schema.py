"""alembic/versions/0001_initial_schema.py — Create all tables (SQLite + PostgreSQL compatible)."""
from __future__ import annotations
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── users ─────────────────────────────────────────────────────────────
    op.create_table(
        "users",
        sa.Column("id",              sa.String(36),  nullable=False),
        sa.Column("email",           sa.String(255), nullable=False),
        sa.Column("username",        sa.String(100), nullable=False),
        sa.Column("full_name",       sa.String(255), nullable=True),
        sa.Column("hashed_password", sa.Text(),      nullable=False),
        sa.Column("is_active",       sa.Boolean(),   nullable=False, server_default="1"),
        sa.Column("is_verified",     sa.Boolean(),   nullable=False, server_default="0"),
        sa.Column("role",            sa.String(50),  nullable=False, server_default="user"),
        sa.Column("created_at",      sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at",      sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_id",       "users", ["id"])
    op.create_index("ix_users_email",    "users", ["email"],    unique=True)
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    # ── documents ─────────────────────────────────────────────────────────
    op.create_table(
        "documents",
        sa.Column("id",                sa.String(36),  nullable=False),
        sa.Column("filename",          sa.String(500), nullable=False),
        sa.Column("original_filename", sa.String(500), nullable=False),
        sa.Column("file_type",         sa.String(10),  nullable=False),
        sa.Column("file_size",         sa.BigInteger(),nullable=False),
        sa.Column("file_path",         sa.Text(),      nullable=False),
        sa.Column("status",            sa.String(20),  nullable=False, server_default="pending"),
        sa.Column("page_count",        sa.Integer(),   nullable=True),
        sa.Column("chunk_count",       sa.Integer(),   nullable=True),
        sa.Column("error_message",     sa.Text(),      nullable=True),
        sa.Column("title",             sa.String(500), nullable=True),
        sa.Column("description",       sa.Text(),      nullable=True),
        sa.Column("owner_id",          sa.String(36),  nullable=False),
        sa.Column("created_at",        sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at",        sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_documents_id",       "documents", ["id"])
    op.create_index("ix_documents_owner_id", "documents", ["owner_id"])
    op.create_index("ix_documents_status",   "documents", ["status"])

    # ── document_chunks ───────────────────────────────────────────────────
    op.create_table(
        "document_chunks",
        sa.Column("id",              sa.String(36), nullable=False),
        sa.Column("content",         sa.Text(),     nullable=False),
        sa.Column("chunk_index",     sa.Integer(),  nullable=False),
        sa.Column("page_number",     sa.Integer(),  nullable=True),
        sa.Column("start_char",      sa.Integer(),  nullable=True),
        sa.Column("end_char",        sa.Integer(),  nullable=True),
        sa.Column("embedding_model", sa.String(200),nullable=True),
        sa.Column("document_id",     sa.String(36), nullable=False),
        sa.Column("created_at",      sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at",      sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_document_chunks_id",          "document_chunks", ["id"])
    op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])

    # ── chat_history ──────────────────────────────────────────────────────
    op.create_table(
        "chat_history",
        sa.Column("id",               sa.String(36), nullable=False),
        sa.Column("question",         sa.Text(),     nullable=False),
        sa.Column("answer",           sa.Text(),     nullable=False),
        sa.Column("sources",          sa.Text(),     nullable=True),   # JSON string (SQLite has no JSONB)
        sa.Column("chunks_retrieved", sa.Integer(),  nullable=True),
        sa.Column("answer_confidence",sa.Float(),    nullable=True),
        sa.Column("llm_model",        sa.Text(),     nullable=True),
        sa.Column("user_id",          sa.String(36), nullable=False),
        sa.Column("document_id",      sa.String(36), nullable=True),
        sa.Column("created_at",       sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at",       sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"],     ["users.id"],     ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_chat_history_id",          "chat_history", ["id"])
    op.create_index("ix_chat_history_user_id",     "chat_history", ["user_id"])
    op.create_index("ix_chat_history_document_id", "chat_history", ["document_id"])


def downgrade() -> None:
    op.drop_table("chat_history")
    op.drop_table("document_chunks")
    op.drop_table("documents")
    op.drop_table("users")
