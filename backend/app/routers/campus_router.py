from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..auth import get_current_user_optional
from ..database import get_db
from ..models import Announcement, Building, CampusEdge, CampusNode, ParkingLot, User
from ..seed_data import CAMPUS_CONFIG
from ..services.navigation_service import get_predictor

router = APIRouter(prefix="/api/campus", tags=["Campus Data"])


@router.get("/graph")
def get_campus_graph(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    nodes = db.query(CampusNode).order_by(CampusNode.node_num.asc()).all()
    edges = db.query(CampusEdge).order_by(CampusEdge.id.asc()).all()
    buildings = db.query(Building).all()
    lots = db.query(ParkingLot).all()

    role_filter = ["all"]
    if user and user.role in ("student", "faculty", "admin"):
        role_filter.append(user.role)
    announcements = (
        db.query(Announcement)
        .filter(Announcement.target_role.in_(role_filter))
        .order_by(Announcement.created_at.desc())
        .limit(10)
        .all()
    )

    return {
        "config": CAMPUS_CONFIG,
        "ml_benchmark": get_predictor().get_benchmark_summary(),
        "nodes": [
            {
                "id": n.id,
                "node_num": n.node_num,
                "name": n.name,
                "category": n.category,
                "x_px": n.x_px,
                "y_px": n.y_px,
                "lat": n.lat,
                "lon": n.lon,
                "description": n.description,
                "accessibility_info": n.accessibility_info,
                "is_accessible": n.is_accessible,
                "is_restricted": n.is_restricted,
            }
            for n in nodes
        ],
        "edges": [
            {
                "id": e.id,
                "edge_code": e.edge_code,
                "source_id": e.source_id,
                "target_id": e.target_id,
                "distance_m": e.distance_m,
                "pathway_type": e.pathway_type,
                "road_name": e.road_name,
                "is_one_way": e.is_one_way,
                "is_accessible": e.is_accessible,
                "is_closed": e.is_closed,
                "maintenance_status": e.maintenance_status,
                "restriction_note": e.restriction_note,
            }
            for e in edges
        ],
        "buildings": [
            {
                "id": b.id,
                "name": b.name,
                "x_px": b.x_px,
                "y_px": b.y_px,
                "width_px": b.width_px,
                "height_px": b.height_px,
                "floors": b.floors,
                "has_lift": b.has_lift,
                "has_ramp": b.has_ramp,
                "description": b.description,
            }
            for b in buildings
        ],
        "parking_lots": [
            {
                "id": p.id,
                "x_px": p.x_px,
                "y_px": p.y_px,
                "width_px": p.width_px,
                "height_px": p.height_px,
                "vehicle_kind": p.vehicle_kind,
                "fill_ratio": p.fill_ratio,
                "capacity_label": p.capacity_label,
            }
            for p in lots
        ],
        "announcements": [
            {
                "id": a.id,
                "title": a.title,
                "body": a.body,
                "target_role": a.target_role,
                "priority": a.priority,
                "created_at": a.created_at.isoformat(),
            }
            for a in announcements
        ],
    }


@router.get("/locations")
def list_locations(
    category: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(CampusNode).filter(CampusNode.name.isnot(None))
    if category and category != "all":
        query = query.filter(CampusNode.category == category)
    rows = query.order_by(CampusNode.node_num.asc()).all()
    if q:
        ql = q.strip().lower()
        rows = [r for r in rows if ql in (r.name or "").lower() or ql in r.id.lower() or ql in (r.description or "").lower()]
    return {
        "locations": [
            {
                "id": n.id,
                "node_num": n.node_num,
                "name": n.name,
                "category": n.category,
                "x_px": n.x_px,
                "y_px": n.y_px,
                "description": n.description,
                "accessibility_info": n.accessibility_info,
                "is_accessible": n.is_accessible,
                "is_restricted": n.is_restricted,
            }
            for n in rows
        ]
    }
