import json
import math
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from ..auth import hash_password, require_roles
from ..database import get_db
from ..models import (
    Announcement,
    Building,
    CampusEdge,
    CampusNode,
    KnowledgeEntry,
    RoadDamageReport,
    UnansweredQuery,
    User,
)
from ..schemas import (
    AdminUserCreate,
    AdminUserUpdate,
    AnnouncementCreate,
    BuildingUpdate,
    DamageReportCreate,
    DamageReportUpdate,
    EdgeCreate,
    EdgeUpdate,
    KnowledgeCreate,
    KnowledgeUpdate,
    NodeCreate,
    NodeUpdate,
    UnansweredResolve,
)
from ..seed_data import CAMPUS_CONFIG
from ..services.analytics_service import get_system_monitoring

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin Control Centre"],
    dependencies=[Depends(require_roles("admin"))],
)


@router.get("/monitoring")
def system_monitoring(db: Session = Depends(get_db)):
    return get_system_monitoring(db)


# ---- A. Campus Locations & Buildings ----
@router.post("/nodes", status_code=status.HTTP_201_CREATED)
def create_node(payload: NodeCreate, db: Session = Depends(get_db)):
    nid = payload.id.strip().upper()
    if db.query(CampusNode).filter(CampusNode.id == nid).first():
        raise HTTPException(status_code=409, detail=f"Location ID '{nid}' already exists.")
    max_num = db.query(func.max(CampusNode.node_num)).scalar() or 0
    b = CAMPUS_CONFIG["gpsBounds"]
    lat = round(b["latN"] - (payload.y_px / CAMPUS_CONFIG["mapHeight"]) * (b["latN"] - b["latS"]), 6)
    lon = round(b["lonW"] + (payload.x_px / CAMPUS_CONFIG["mapWidth"]) * (b["lonE"] - b["lonW"]), 6)
    node = CampusNode(
        id=nid,
        node_num=int(max_num) + 1,
        name=payload.name.strip() if payload.name else None,
        category=payload.category,
        x_px=payload.x_px,
        y_px=payload.y_px,
        lat=lat,
        lon=lon,
        description=payload.description,
        accessibility_info=payload.accessibility_info,
        is_accessible=payload.is_accessible,
        is_restricted=payload.is_restricted,
    )
    db.add(node)
    db.commit()
    db.refresh(node)
    return {"node": {"id": node.id, "node_num": node.node_num, "name": node.name}}


@router.put("/nodes/{node_id}")
def update_node(node_id: str, payload: NodeUpdate, db: Session = Depends(get_db)):
    node = db.query(CampusNode).filter(CampusNode.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Campus location not found.")
    for field in ("name", "category", "x_px", "y_px", "description", "accessibility_info", "is_accessible", "is_restricted"):
        val = getattr(payload, field)
        if val is not None:
            setattr(node, field, val)
    db.commit()
    return {"message": f"Updated campus location {node.id}."}


@router.delete("/nodes/{node_id}")
def delete_node(node_id: str, db: Session = Depends(get_db)):
    node = db.query(CampusNode).filter(CampusNode.id == node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Campus location not found.")
    db.delete(node)
    db.commit()
    return {"message": f"Deleted campus location {node_id} and connected edges."}


@router.put("/buildings/{building_id}")
def update_building(building_id: str, payload: BuildingUpdate, db: Session = Depends(get_db)):
    bld = db.query(Building).filter(Building.id == building_id).first()
    if not bld:
        raise HTTPException(status_code=404, detail="Building not found.")
    for field in ("name", "floors", "has_lift", "has_ramp", "description"):
        val = getattr(payload, field)
        if val is not None:
            setattr(bld, field, val)
    db.commit()
    return {"message": f"Updated building {building_id}."}


# ---- B. Road & Pathway Management ----
@router.post("/edges", status_code=status.HTTP_201_CREATED)
def create_edge(payload: EdgeCreate, db: Session = Depends(get_db)):
    src = db.query(CampusNode).filter(CampusNode.id == payload.source_id).first()
    dst = db.query(CampusNode).filter(CampusNode.id == payload.target_id).first()
    if not src or not dst:
        raise HTTPException(status_code=404, detail="Source or target node does not exist.")
    if payload.source_id == payload.target_id:
        raise HTTPException(status_code=400, detail="Source and target cannot be identical.")

    dist_m = payload.distance_m or max(
        1, int(round(math.hypot(src.x_px - dst.x_px, src.y_px - dst.y_px) * CAMPUS_CONFIG["metersPerPixel"]))
    )
    max_id = db.query(func.max(CampusEdge.id)).scalar() or 0
    edge = CampusEdge(
        edge_code=f"E{int(max_id) + 1:03d}",
        source_id=src.id,
        target_id=dst.id,
        distance_m=dist_m,
        pathway_type=payload.pathway_type,
        road_name=payload.road_name,
        is_one_way=payload.is_one_way,
        is_accessible=payload.is_accessible,
        is_closed=payload.is_closed,
        maintenance_status=payload.maintenance_status,
        restriction_note=payload.restriction_note,
    )
    db.add(edge)
    db.commit()
    db.refresh(edge)
    return {"edge": {"id": edge.id, "edge_code": edge.edge_code, "distance_m": edge.distance_m}}


@router.put("/edges/{edge_id}")
def update_edge(edge_id: int, payload: EdgeUpdate, db: Session = Depends(get_db)):
    edge = db.query(CampusEdge).filter(CampusEdge.id == edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="Pathway edge not found.")
    for field in ("pathway_type", "road_name", "distance_m", "is_one_way", "is_accessible", "is_closed", "maintenance_status", "restriction_note"):
        val = getattr(payload, field)
        if val is not None:
            setattr(edge, field, val)
    db.commit()
    return {"message": f"Updated pathway {edge.edge_code}."}


@router.delete("/edges/{edge_id}")
def delete_edge(edge_id: int, db: Session = Depends(get_db)):
    edge = db.query(CampusEdge).filter(CampusEdge.id == edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="Pathway edge not found.")
    db.delete(edge)
    db.commit()
    return {"message": f"Deleted pathway {edge_id}."}


# ---- C. Damaged Road & Pathway Maintenance ----
@router.get("/damage-reports")
def list_damage_reports(db: Session = Depends(get_db)):
    reports = db.query(RoadDamageReport).order_by(RoadDamageReport.created_at.desc()).all()
    edges = {e.id: e for e in db.query(CampusEdge).all()}
    nodes = {n.id: (n.name or n.id) for n in db.query(CampusNode).all()}
    return {
        "reports": [
            {
                "id": r.id,
                "edge_id": r.edge_id,
                "edge_code": edges[r.edge_id].edge_code if r.edge_id in edges else "",
                "segment_label": (
                    f"{nodes.get(edges[r.edge_id].source_id, '')} ↔ {nodes.get(edges[r.edge_id].target_id, '')}"
                    if r.edge_id in edges
                    else ""
                ),
                "road_name": edges[r.edge_id].road_name if r.edge_id in edges else "",
                "severity": r.severity,
                "status": r.status,
                "description": r.description,
                "expected_reopen_date": r.expected_reopen_date,
                "created_at": r.created_at.isoformat(),
                "updated_at": r.updated_at.isoformat(),
            }
            for r in reports
        ]
    }


@router.post("/damage-reports", status_code=status.HTTP_201_CREATED)
def create_damage_report(
    payload: DamageReportCreate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    edge = db.query(CampusEdge).filter(CampusEdge.id == payload.edge_id).first()
    if not edge:
        raise HTTPException(status_code=404, detail="Pathway edge not found.")
    report = RoadDamageReport(
        edge_id=edge.id,
        severity=payload.severity,
        status=payload.status,
        description=payload.description,
        expected_reopen_date=payload.expected_reopen_date,
        reported_by=admin.id,
    )
    db.add(report)
    if payload.restrict_access and payload.status != "repaired":
        edge.is_closed = True
        edge.maintenance_status = "damaged" if payload.status == "reported" else payload.status if payload.status in ("restricted", "maintenance") else "damaged"
        edge.restriction_note = payload.description
    db.commit()
    db.refresh(report)
    return {"report_id": report.id, "message": f"Damage reported and pathway {edge.edge_code} updated."}


@router.put("/damage-reports/{report_id}")
def update_damage_report(report_id: int, payload: DamageReportUpdate, db: Session = Depends(get_db)):
    report = db.query(RoadDamageReport).filter(RoadDamageReport.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Damage report not found.")
    if payload.severity is not None:
        report.severity = payload.severity
    if payload.status is not None:
        report.status = payload.status
    if payload.description is not None:
        report.description = payload.description
    if payload.expected_reopen_date is not None:
        report.expected_reopen_date = payload.expected_reopen_date

    edge = db.query(CampusEdge).filter(CampusEdge.id == report.edge_id).first()
    if edge:
        if payload.status == "repaired" or payload.reopen_pathway:
            edge.is_closed = False
            edge.maintenance_status = "open"
            edge.restriction_note = ""
        elif payload.status in ("reported", "under_repair", "restricted"):
            edge.is_closed = True
            edge.maintenance_status = "damaged" if payload.status == "reported" else ("maintenance" if payload.status == "under_repair" else "restricted")
            edge.restriction_note = report.description

    db.commit()
    return {"message": f"Damage report #{report_id} updated."}


# ---- E. User Management ----
@router.get("/users")
def list_users(db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id.asc()).all()
    return {
        "users": [
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "department": u.department,
                "reg_no": u.reg_no,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
            for u in users
        ]
    }


@router.post("/users", status_code=status.HTTP_201_CREATED)
def admin_create_user(payload: AdminUserCreate, db: Session = Depends(get_db)):
    uname = payload.username.strip().lower()
    email = payload.email.strip().lower()
    if db.query(User).filter(or_(User.username == uname, User.email == email)).first():
        raise HTTPException(status_code=409, detail="Username or email already exists.")
    u = User(
        username=uname,
        email=email,
        full_name=payload.full_name.strip(),
        role=payload.role,
        password_hash=hash_password(payload.password),
        department=payload.department.strip(),
        reg_no=payload.reg_no.strip(),
        is_active=True,
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return {"user_id": u.id, "message": f"Created {u.role} account '{u.username}'."}


@router.put("/users/{user_id}")
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdate,
    current_admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")

    if u.id == current_admin.id:
        if payload.is_active is False:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot disable their own currently signed-in account.",
            )
        if payload.role is not None and payload.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Administrators cannot demote their own currently signed-in account.",
            )

    if payload.email is not None:
        norm_email = payload.email.strip().lower()
        if "@" not in norm_email or "." not in norm_email.split("@")[-1]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid email format.")
        dup = db.query(User).filter(User.email == norm_email, User.id != u.id).first()
        if dup:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already in use by another account.")
        u.email = norm_email

    for field in ("full_name", "role", "department", "reg_no", "is_active"):
        val = getattr(payload, field)
        if val is not None:
            if field in ("full_name", "department", "reg_no"):
                val = val.strip()
                if field == "full_name" and not val:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Full name cannot be empty.")
            setattr(u, field, val)
    db.commit()
    return {"message": f"Updated user {u.username}."}


# ---- F. Chatbot Knowledge Base & Unanswered Queries ----
@router.get("/knowledge")
def admin_list_knowledge(db: Session = Depends(get_db)):
    rows = db.query(KnowledgeEntry).order_by(KnowledgeEntry.id.asc()).all()
    return {
        "entries": [
            {
                "id": e.id,
                "topic_key": e.topic_key,
                "node_id": e.node_id,
                "category": e.category,
                "title": e.title,
                "content_en": e.content_en,
                "translations": json.loads(e.translations_json or "{}"),
                "keywords": e.keywords,
                "is_faq": e.is_faq,
            }
            for e in rows
        ]
    }


@router.post("/knowledge", status_code=status.HTTP_201_CREATED)
def admin_create_knowledge(payload: KnowledgeCreate, db: Session = Depends(get_db)):
    key = payload.topic_key.strip().upper()
    if db.query(KnowledgeEntry).filter(KnowledgeEntry.topic_key == key).first():
        raise HTTPException(status_code=409, detail=f"Topic key '{key}' already exists.")
    entry = KnowledgeEntry(
        topic_key=key,
        node_id=payload.node_id,
        category=payload.category,
        title=payload.title,
        content_en=payload.content_en,
        translations_json=json.dumps(payload.translations or {}, ensure_ascii=False),
        keywords=payload.keywords,
        is_faq=payload.is_faq,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return {"id": entry.id, "message": f"Added knowledge entry '{entry.title}'."}


@router.put("/knowledge/{entry_id}")
def admin_update_knowledge(entry_id: int, payload: KnowledgeUpdate, db: Session = Depends(get_db)):
    entry = db.query(KnowledgeEntry).filter(KnowledgeEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Knowledge entry not found.")
    for field in ("node_id", "category", "title", "content_en", "keywords", "is_faq"):
        val = getattr(payload, field)
        if val is not None:
            setattr(entry, field, val)
    if payload.translations is not None:
        entry.translations_json = json.dumps(payload.translations, ensure_ascii=False)
    db.commit()
    return {"message": f"Updated knowledge entry #{entry_id}."}


@router.delete("/knowledge/{entry_id}")
def admin_delete_knowledge(entry_id: int, db: Session = Depends(get_db)):
    entry = db.query(KnowledgeEntry).filter(KnowledgeEntry.id == entry_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Knowledge entry not found.")
    db.delete(entry)
    db.commit()
    return {"message": "Knowledge entry deleted."}


@router.get("/unanswered")
def list_unanswered(db: Session = Depends(get_db)):
    rows = db.query(UnansweredQuery).order_by(UnansweredQuery.created_at.desc()).all()
    return {
        "queries": [
            {
                "id": q.id,
                "language": q.language,
                "query_text": q.query_text,
                "resolved": q.resolved,
                "admin_notes": q.admin_notes,
                "created_at": q.created_at.isoformat(),
            }
            for q in rows
        ]
    }


@router.put("/unanswered/{query_id}")
def resolve_unanswered(query_id: int, payload: UnansweredResolve, db: Session = Depends(get_db)):
    q = db.query(UnansweredQuery).filter(UnansweredQuery.id == query_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Unanswered query record not found.")
    q.resolved = payload.resolved
    q.admin_notes = payload.admin_notes
    db.commit()
    return {"message": "Updated unanswered query status."}


@router.post("/announcements", status_code=status.HTTP_201_CREATED)
def create_announcement(
    payload: AnnouncementCreate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    a = Announcement(
        title=payload.title,
        body=payload.body,
        target_role=payload.target_role,
        priority=payload.priority,
        created_by=admin.id,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "message": "Announcement published."}


@router.delete("/announcements/{ann_id}")
def delete_announcement(ann_id: int, db: Session = Depends(get_db)):
    a = db.query(Announcement).filter(Announcement.id == ann_id).first()
    if not a:
        raise HTTPException(status_code=404, detail="Announcement not found.")
    db.delete(a)
    db.commit()
    return {"message": "Announcement deleted."}
