"""Pydantic request and response schemas for Presidency University - Campus Connect 3D."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


def _validate_strong_password(value: str) -> str:
    trimmed = value.strip()
    if len(trimmed) < 8 or not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
        raise ValueError("Password must be at least 8 non-space characters and include both letters and numbers.")
    return value


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identifier: str = Field(..., min_length=2, max_length=160)
    password: str = Field(..., min_length=4, max_length=128)
    expected_role: Optional[str] = None


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=160)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="student")
    department: str = ""
    reg_no: str = ""

    @field_validator("email")
    @classmethod
    def check_email_format(cls, value: str) -> str:
        email = value.strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        return email


class PasswordResetRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    identifier: str = Field(..., min_length=2, max_length=160)


class PasswordResetConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def check_password_strength(cls, value: str) -> str:
        return _validate_strong_password(value)


class UserProfileUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: Optional[str] = None
    department: Optional[str] = None
    reg_no: Optional[str] = None


class RouteRequest(BaseModel):
    source_id: str
    destination_id: str
    algo: str = Field(default="dijkstra", pattern="^(dijkstra|astar)$")
    weight_mode: str = Field(default="distance", pattern="^(distance|time)$")
    congestion: float = Field(default=0.0, ge=0.0, le=100.0)
    weather: str = Field(default="clear", pattern="^(clear|rain|hot)$")
    time_slot: str = Field(default="offpeak", pattern="^(offpeak|morning|lunch)$")
    language: str = Field(default="en", pattern="^(en|kn|hi|ta|te|ml)$")
    record_history: bool = True


class IndoorRouteRequest(BaseModel):
    building_id: str
    from_id: str = "ENT"
    to_id: str
    mode: str = Field(default="auto", pattern="^(auto|stairs|lift)$")


class ChatbotAskRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    language: str = Field(default="en", pattern="^(en|kn|hi|ta|te|ml)$")
    current_source: Optional[str] = None
    algo: str = "dijkstra"
    weight_mode: str = "distance"
    congestion: float = 0.0
    weather: str = "clear"
    time_slot: str = "offpeak"


class FavoriteCreate(BaseModel):
    node_id: str
    label: Optional[str] = None


class NodeCreate(BaseModel):
    id: str = Field(..., min_length=1, max_length=32)
    name: Optional[str] = None
    category: str = "facility"
    x_px: float
    y_px: float
    description: str = ""
    accessibility_info: str = "Step-free paved walkway"
    is_accessible: bool = True
    is_restricted: bool = False


class NodeUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    x_px: Optional[float] = None
    y_px: Optional[float] = None
    description: Optional[str] = None
    accessibility_info: Optional[str] = None
    is_accessible: Optional[bool] = None
    is_restricted: Optional[bool] = None


class BuildingUpdate(BaseModel):
    name: Optional[str] = None
    floors: Optional[int] = Field(default=None, ge=1, le=12)
    has_lift: Optional[bool] = None
    has_ramp: Optional[bool] = None
    description: Optional[str] = None


class EdgeCreate(BaseModel):
    source_id: str
    target_id: str
    pathway_type: str = Field(default="r", pattern="^(ave|r|f)$")
    road_name: str = "Campus Road"
    distance_m: Optional[int] = None
    is_one_way: bool = False
    is_accessible: bool = True
    is_closed: bool = False
    maintenance_status: str = Field(default="open", pattern="^(open|damaged|maintenance|restricted)$")
    restriction_note: str = ""


class EdgeUpdate(BaseModel):
    pathway_type: Optional[str] = Field(default=None, pattern="^(ave|r|f)$")
    road_name: Optional[str] = None
    distance_m: Optional[int] = None
    is_one_way: Optional[bool] = None
    is_accessible: Optional[bool] = None
    is_closed: Optional[bool] = None
    maintenance_status: Optional[str] = Field(default=None, pattern="^(open|damaged|maintenance|restricted)$")
    restriction_note: Optional[str] = None


class DamageReportCreate(BaseModel):
    edge_id: int
    severity: str = Field(default="moderate", pattern="^(minor|moderate|severe)$")
    status: str = Field(default="under_repair", pattern="^(reported|under_repair|restricted|repaired)$")
    description: str = Field(..., min_length=3)
    expected_reopen_date: Optional[str] = None
    restrict_access: bool = True


class DamageReportUpdate(BaseModel):
    severity: Optional[str] = Field(default=None, pattern="^(minor|moderate|severe)$")
    status: Optional[str] = Field(default=None, pattern="^(reported|under_repair|restricted|repaired)$")
    description: Optional[str] = None
    expected_reopen_date: Optional[str] = None
    reopen_pathway: Optional[bool] = None


class AdminUserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=160)
    full_name: str = Field(..., min_length=2, max_length=120)
    role: str = Field(..., pattern="^(student|faculty|admin)$")
    password: str = Field(..., min_length=6, max_length=128)
    department: str = ""
    reg_no: str = ""


class AdminUserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    role: Optional[str] = Field(default=None, pattern="^(student|faculty|admin)$")
    department: Optional[str] = None
    reg_no: Optional[str] = None
    is_active: Optional[bool] = None


class KnowledgeCreate(BaseModel):
    topic_key: str = Field(..., min_length=2, max_length=64)
    node_id: Optional[str] = None
    category: str = "facility"
    title: str = Field(..., min_length=2, max_length=180)
    content_en: str = Field(..., min_length=5)
    translations: Dict[str, str] = Field(default_factory=dict)
    keywords: str = ""
    is_faq: bool = True


class KnowledgeUpdate(BaseModel):
    node_id: Optional[str] = None
    category: Optional[str] = None
    title: Optional[str] = None
    content_en: Optional[str] = None
    translations: Optional[Dict[str, str]] = None
    keywords: Optional[str] = None
    is_faq: Optional[bool] = None


class UnansweredResolve(BaseModel):
    resolved: bool = True
    admin_notes: str = ""


class AnnouncementCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=180)
    body: str = Field(..., min_length=5)
    target_role: str = Field(default="all", pattern="^(all|student|faculty)$")
    priority: str = Field(default="normal", pattern="^(normal|important)$")
