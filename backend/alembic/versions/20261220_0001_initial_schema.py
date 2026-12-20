"""Initial cross-database schema for Presidency University Campus Connect 3D.

Revision ID: 20261220_0001
Revises:
Create Date: 2026-12-20 16:45:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "20261220_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    if op.get_context().as_sql:
        return False
    return inspect(op.get_bind()).has_table(name)


def upgrade() -> None:
    if not _has_table("users"):
        op.create_table(
            "users",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("username", sa.String(length=64), nullable=False),
            sa.Column("email", sa.String(length=160), nullable=False),
            sa.Column("full_name", sa.String(length=120), nullable=False),
            sa.Column("role", sa.String(length=24), nullable=False),
            sa.Column("password_hash", sa.String(length=255), nullable=False),
            sa.Column("department", sa.String(length=120), nullable=True),
            sa.Column("reg_no", sa.String(length=64), nullable=True),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_users_id"), "users", ["id"], unique=False)
        op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)
        op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
        op.create_index(op.f("ix_users_role"), "users", ["role"], unique=False)

    if not _has_table("password_reset_tokens"):
        op.create_table(
            "password_reset_tokens",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("token_hash", sa.String(length=64), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_password_reset_tokens_id"), "password_reset_tokens", ["id"], unique=False)
        op.create_index(op.f("ix_password_reset_tokens_user_id"), "password_reset_tokens", ["user_id"], unique=False)
        op.create_index(op.f("ix_password_reset_tokens_token_hash"), "password_reset_tokens", ["token_hash"], unique=True)

    if not _has_table("campus_nodes"):
        op.create_table(
            "campus_nodes",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("node_num", sa.Integer(), nullable=False),
            sa.Column("name", sa.String(length=140), nullable=True),
            sa.Column("category", sa.String(length=48), nullable=False),
            sa.Column("x_px", sa.Float(), nullable=False),
            sa.Column("y_px", sa.Float(), nullable=False),
            sa.Column("lat", sa.Float(), nullable=True),
            sa.Column("lon", sa.Float(), nullable=True),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("accessibility_info", sa.Text(), nullable=False),
            sa.Column("is_accessible", sa.Boolean(), nullable=False),
            sa.Column("is_restricted", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("node_num"),
        )
        op.create_index(op.f("ix_campus_nodes_id"), "campus_nodes", ["id"], unique=False)

    if not _has_table("buildings"):
        op.create_table(
            "buildings",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("name", sa.String(length=140), nullable=False),
            sa.Column("x_px", sa.Float(), nullable=False),
            sa.Column("y_px", sa.Float(), nullable=False),
            sa.Column("width_px", sa.Float(), nullable=False),
            sa.Column("height_px", sa.Float(), nullable=False),
            sa.Column("floors", sa.Integer(), nullable=False),
            sa.Column("has_lift", sa.Boolean(), nullable=False),
            sa.Column("has_ramp", sa.Boolean(), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.ForeignKeyConstraint(["id"], ["campus_nodes.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if not _has_table("parking_lots"):
        op.create_table(
            "parking_lots",
            sa.Column("id", sa.String(length=32), nullable=False),
            sa.Column("x_px", sa.Float(), nullable=False),
            sa.Column("y_px", sa.Float(), nullable=False),
            sa.Column("width_px", sa.Float(), nullable=False),
            sa.Column("height_px", sa.Float(), nullable=False),
            sa.Column("vehicle_kind", sa.String(length=16), nullable=False),
            sa.Column("fill_ratio", sa.Float(), nullable=False),
            sa.Column("capacity_label", sa.String(length=80), nullable=False),
            sa.ForeignKeyConstraint(["id"], ["campus_nodes.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )

    if not _has_table("campus_edges"):
        op.create_table(
            "campus_edges",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("edge_code", sa.String(length=16), nullable=False),
            sa.Column("source_id", sa.String(length=32), nullable=False),
            sa.Column("target_id", sa.String(length=32), nullable=False),
            sa.Column("distance_m", sa.Integer(), nullable=False),
            sa.Column("pathway_type", sa.String(length=8), nullable=False),
            sa.Column("road_name", sa.String(length=120), nullable=False),
            sa.Column("is_one_way", sa.Boolean(), nullable=False),
            sa.Column("is_accessible", sa.Boolean(), nullable=False),
            sa.Column("is_closed", sa.Boolean(), nullable=False),
            sa.Column("maintenance_status", sa.String(length=24), nullable=False),
            sa.Column("restriction_note", sa.Text(), nullable=False),
            sa.ForeignKeyConstraint(["source_id"], ["campus_nodes.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["target_id"], ["campus_nodes.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_campus_edges_id"), "campus_edges", ["id"], unique=False)
        op.create_index(op.f("ix_campus_edges_edge_code"), "campus_edges", ["edge_code"], unique=True)

    if not _has_table("road_damage_reports"):
        op.create_table(
            "road_damage_reports",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("edge_id", sa.Integer(), nullable=False),
            sa.Column("severity", sa.String(length=24), nullable=False),
            sa.Column("status", sa.String(length=24), nullable=False),
            sa.Column("description", sa.Text(), nullable=False),
            sa.Column("expected_reopen_date", sa.String(length=32), nullable=True),
            sa.Column("reported_by", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["edge_id"], ["campus_edges.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["reported_by"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_road_damage_reports_id"), "road_damage_reports", ["id"], unique=False)

    if not _has_table("knowledge_entries"):
        op.create_table(
            "knowledge_entries",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("topic_key", sa.String(length=64), nullable=False),
            sa.Column("node_id", sa.String(length=32), nullable=True),
            sa.Column("category", sa.String(length=48), nullable=False),
            sa.Column("title", sa.String(length=180), nullable=False),
            sa.Column("content_en", sa.Text(), nullable=False),
            sa.Column("translations_json", sa.Text(), nullable=False),
            sa.Column("keywords", sa.Text(), nullable=False),
            sa.Column("is_faq", sa.Boolean(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["node_id"], ["campus_nodes.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_knowledge_entries_id"), "knowledge_entries", ["id"], unique=False)
        op.create_index(op.f("ix_knowledge_entries_topic_key"), "knowledge_entries", ["topic_key"], unique=True)

    if not _has_table("navigation_history"):
        op.create_table(
            "navigation_history",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=True),
            sa.Column("role", sa.String(length=24), nullable=False),
            sa.Column("source_id", sa.String(length=32), nullable=False),
            sa.Column("destination_id", sa.String(length=32), nullable=False),
            sa.Column("algorithm", sa.String(length=24), nullable=False),
            sa.Column("weight_mode", sa.String(length=24), nullable=False),
            sa.Column("distance_m", sa.Integer(), nullable=False),
            sa.Column("duration_sec", sa.Float(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_navigation_history_id"), "navigation_history", ["id"], unique=False)

    if not _has_table("favorite_locations"):
        op.create_table(
            "favorite_locations",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=False),
            sa.Column("node_id", sa.String(length=32), nullable=False),
            sa.Column("label", sa.String(length=120), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["node_id"], ["campus_nodes.id"], ondelete="CASCADE"),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("user_id", "node_id", name="uq_user_fav_node"),
        )
        op.create_index(op.f("ix_favorite_locations_id"), "favorite_locations", ["id"], unique=False)

    if not _has_table("announcements"):
        op.create_table(
            "announcements",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("title", sa.String(length=180), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("target_role", sa.String(length=24), nullable=False),
            sa.Column("priority", sa.String(length=24), nullable=False),
            sa.Column("created_by", sa.Integer(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_announcements_id"), "announcements", ["id"], unique=False)

    if not _has_table("chatbot_logs"):
        op.create_table(
            "chatbot_logs",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("user_id", sa.Integer(), nullable=True),
            sa.Column("role", sa.String(length=24), nullable=False),
            sa.Column("language", sa.String(length=8), nullable=False),
            sa.Column("query_text", sa.Text(), nullable=False),
            sa.Column("detected_intent", sa.String(length=48), nullable=False),
            sa.Column("matched_node_ids", sa.String(length=120), nullable=False),
            sa.Column("was_answered", sa.Boolean(), nullable=False),
            sa.Column("response_preview", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_chatbot_logs_id"), "chatbot_logs", ["id"], unique=False)

    if not _has_table("unanswered_queries"):
        op.create_table(
            "unanswered_queries",
            sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
            sa.Column("language", sa.String(length=8), nullable=False),
            sa.Column("query_text", sa.Text(), nullable=False),
            sa.Column("resolved", sa.Boolean(), nullable=False),
            sa.Column("admin_notes", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index(op.f("ix_unanswered_queries_id"), "unanswered_queries", ["id"], unique=False)


def downgrade() -> None:
    for table_name in (
        "unanswered_queries",
        "chatbot_logs",
        "announcements",
        "favorite_locations",
        "navigation_history",
        "knowledge_entries",
        "road_damage_reports",
        "campus_edges",
        "parking_lots",
        "buildings",
        "campus_nodes",
        "password_reset_tokens",
        "users",
    ):
        if _has_table(table_name):
            op.drop_table(table_name)
