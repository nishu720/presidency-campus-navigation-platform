from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..auth import require_roles
from ..database import get_db
from ..models import Announcement, CampusNode, FavoriteLocation, NavigationHistory, User
from ..schemas import FavoriteCreate

router = APIRouter(
    prefix="/api/user",
    tags=["Student & Faculty Dashboard"],
    dependencies=[Depends(require_roles("student", "faculty", "admin"))],
)


@router.get("/dashboard")
def get_user_dashboard(
    user: User = Depends(require_roles("student", "faculty", "admin")),
    db: Session = Depends(get_db),
):
    node_names = {n.id: (n.name or n.id) for n in db.query(CampusNode).all()}

    history = (
        db.query(NavigationHistory)
        .filter(NavigationHistory.user_id == user.id)
        .order_by(NavigationHistory.created_at.desc())
        .limit(20)
        .all()
    )

    favorites = (
        db.query(FavoriteLocation)
        .filter(FavoriteLocation.user_id == user.id)
        .order_by(FavoriteLocation.created_at.desc())
        .all()
    )

    freq_rows = (
        db.query(NavigationHistory.destination_id, func.count(NavigationHistory.id).label("visits"))
        .filter(NavigationHistory.user_id == user.id)
        .group_by(NavigationHistory.destination_id)
        .order_by(func.count(NavigationHistory.id).desc())
        .limit(6)
        .all()
    )

    announcements = (
        db.query(Announcement)
        .filter(Announcement.target_role.in_(["all", user.role]))
        .order_by(Announcement.created_at.desc())
        .limit(10)
        .all()
    )

    return {
        "profile": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "department": user.department,
            "reg_no": user.reg_no,
        },
        "history": [
            {
                "id": h.id,
                "source_id": h.source_id,
                "source_name": node_names.get(h.source_id, h.source_id),
                "destination_id": h.destination_id,
                "destination_name": node_names.get(h.destination_id, h.destination_id),
                "algorithm": h.algorithm,
                "weight_mode": h.weight_mode,
                "distance_m": h.distance_m,
                "duration_sec": h.duration_sec,
                "created_at": h.created_at.isoformat(),
            }
            for h in history
        ],
        "favorites": [
            {
                "id": f.id,
                "node_id": f.node_id,
                "name": node_names.get(f.node_id, f.node_id),
                "label": f.label or node_names.get(f.node_id, f.node_id),
                "created_at": f.created_at.isoformat(),
            }
            for f in favorites
        ],
        "frequently_visited": [
            {
                "node_id": nid,
                "name": node_names.get(nid, nid),
                "visits": visits,
            }
            for nid, visits in freq_rows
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


@router.post("/favorites", status_code=status.HTTP_201_CREATED)
def add_favorite(
    payload: FavoriteCreate,
    user: User = Depends(require_roles("student", "faculty", "admin")),
    db: Session = Depends(get_db),
):
    node = db.query(CampusNode).filter(CampusNode.id == payload.node_id).first()
    if not node:
        raise HTTPException(status_code=404, detail="Campus location not found.")
    existing = (
        db.query(FavoriteLocation)
        .filter(FavoriteLocation.user_id == user.id, FavoriteLocation.node_id == payload.node_id)
        .first()
    )
    if existing:
        if payload.label is not None:
            existing.label = payload.label
            db.commit()
        return {"message": "Saved in favourites."}

    fav = FavoriteLocation(user_id=user.id, node_id=payload.node_id, label=payload.label or node.name or node.id)
    db.add(fav)
    db.commit()
    return {"message": f"Added {node.name or node.id} to favourites."}


@router.delete("/favorites/{node_id}")
def remove_favorite(
    node_id: str,
    user: User = Depends(require_roles("student", "faculty", "admin")),
    db: Session = Depends(get_db),
):
    fav = (
        db.query(FavoriteLocation)
        .filter(FavoriteLocation.user_id == user.id, FavoriteLocation.node_id == node_id)
        .first()
    )
    if not fav:
        raise HTTPException(status_code=404, detail="Favourite not found.")
    db.delete(fav)
    db.commit()
    return {"message": "Removed from favourites."}


@router.delete("/history")
def clear_history(
    user: User = Depends(require_roles("student", "faculty", "admin")),
    db: Session = Depends(get_db),
):
    db.query(NavigationHistory).filter(NavigationHistory.user_id == user.id).delete()
    db.commit()
    return {"message": "Navigation history cleared."}
