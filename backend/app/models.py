from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from .database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(160), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    role = Column(String(24), nullable=False, index=True)  # student | faculty | admin
    password_hash = Column(String(255), nullable=False)
    department = Column(String(120), default="")
    reg_no = Column(String(64), default="")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class CampusNode(Base):
    __tablename__ = "campus_nodes"

    id = Column(String(32), primary_key=True, index=True)
    node_num = Column(Integer, unique=True, nullable=False)
    name = Column(String(140), nullable=True)
    category = Column(String(48), nullable=False, default="junction")
    x_px = Column(Float, nullable=False)
    y_px = Column(Float, nullable=False)
    lat = Column(Float, nullable=True)
    lon = Column(Float, nullable=True)
    description = Column(Text, default="", nullable=False)
    accessibility_info = Column(Text, default="Step-free paved walkway", nullable=False)
    is_accessible = Column(Boolean, default=True, nullable=False)
    is_restricted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Building(Base):
    __tablename__ = "buildings"

    id = Column(String(32), ForeignKey("campus_nodes.id", ondelete="CASCADE"), primary_key=True)
    name = Column(String(140), nullable=False)
    x_px = Column(Float, nullable=False)
    y_px = Column(Float, nullable=False)
    width_px = Column(Float, nullable=False)
    height_px = Column(Float, nullable=False)
    floors = Column(Integer, nullable=False, default=3)
    has_lift = Column(Boolean, nullable=False, default=False)
    has_ramp = Column(Boolean, nullable=False, default=True)
    description = Column(Text, default="", nullable=False)


class ParkingLot(Base):
    __tablename__ = "parking_lots"

    id = Column(String(32), ForeignKey("campus_nodes.id", ondelete="CASCADE"), primary_key=True)
    x_px = Column(Float, nullable=False)
    y_px = Column(Float, nullable=False)
    width_px = Column(Float, nullable=False)
    height_px = Column(Float, nullable=False)
    vehicle_kind = Column(String(16), nullable=False)  # bike | car
    fill_ratio = Column(Float, nullable=False, default=0.55)
    capacity_label = Column(String(80), default="", nullable=False)


class CampusEdge(Base):
    __tablename__ = "campus_edges"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    edge_code = Column(String(16), unique=True, nullable=False, index=True)
    source_id = Column(String(32), ForeignKey("campus_nodes.id", ondelete="CASCADE"), nullable=False)
    target_id = Column(String(32), ForeignKey("campus_nodes.id", ondelete="CASCADE"), nullable=False)
    distance_m = Column(Integer, nullable=False)
    pathway_type = Column(String(8), nullable=False, default="r")  # ave | r | f
    road_name = Column(String(120), nullable=False, default="Campus Road")
    is_one_way = Column(Boolean, nullable=False, default=False)
    is_accessible = Column(Boolean, nullable=False, default=True)
    is_closed = Column(Boolean, nullable=False, default=False)
    maintenance_status = Column(String(24), nullable=False, default="open")  # open | damaged | maintenance | restricted
    restriction_note = Column(Text, default="", nullable=False)


class RoadDamageReport(Base):
    __tablename__ = "road_damage_reports"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    edge_id = Column(Integer, ForeignKey("campus_edges.id", ondelete="CASCADE"), nullable=False)
    severity = Column(String(24), nullable=False, default="moderate")  # minor | moderate | severe
    status = Column(String(24), nullable=False, default="reported")  # reported | under_repair | restricted | repaired
    description = Column(Text, nullable=False)
    expected_reopen_date = Column(String(32), nullable=True)
    reported_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class KnowledgeEntry(Base):
    __tablename__ = "knowledge_entries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    topic_key = Column(String(64), unique=True, nullable=False, index=True)
    node_id = Column(String(32), ForeignKey("campus_nodes.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(48), nullable=False)
    title = Column(String(180), nullable=False)
    content_en = Column(Text, nullable=False)
    translations_json = Column(Text, nullable=False, default="{}")
    keywords = Column(Text, nullable=False, default="")
    is_faq = Column(Boolean, nullable=False, default=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class NavigationHistory(Base):
    __tablename__ = "navigation_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    role = Column(String(24), nullable=False, default="visitor")
    source_id = Column(String(32), nullable=False)
    destination_id = Column(String(32), nullable=False)
    algorithm = Column(String(24), nullable=False)
    weight_mode = Column(String(24), nullable=False)
    distance_m = Column(Integer, nullable=False)
    duration_sec = Column(Float, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class FavoriteLocation(Base):
    __tablename__ = "favorite_locations"
    __table_args__ = (UniqueConstraint("user_id", "node_id", name="uq_user_fav_node"),)

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    node_id = Column(String(32), ForeignKey("campus_nodes.id", ondelete="CASCADE"), nullable=False)
    label = Column(String(120), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class Announcement(Base):
    __tablename__ = "announcements"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    title = Column(String(180), nullable=False)
    body = Column(Text, nullable=False)
    target_role = Column(String(24), nullable=False, default="all")
    priority = Column(String(24), nullable=False, default="normal")
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ChatbotLog(Base):
    __tablename__ = "chatbot_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    role = Column(String(24), nullable=False, default="visitor")
    language = Column(String(8), nullable=False, default="en")
    query_text = Column(Text, nullable=False)
    detected_intent = Column(String(48), nullable=False)
    matched_node_ids = Column(String(120), nullable=False, default="")
    was_answered = Column(Boolean, nullable=False, default=True)
    response_preview = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class UnansweredQuery(Base):
    __tablename__ = "unanswered_queries"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    language = Column(String(8), nullable=False, default="en")
    query_text = Column(Text, nullable=False)
    resolved = Column(Boolean, nullable=False, default=False)
    admin_notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
