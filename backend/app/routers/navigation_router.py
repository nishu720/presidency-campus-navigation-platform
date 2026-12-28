from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..auth import get_current_user_optional, require_roles
from ..database import get_db
from ..models import User
from ..schemas import IndoorRouteRequest, RouteRequest
from ..services.navigation_service import (
    calculate_dsa_trace,
    calculate_indoor_route,
    calculate_routes,
)

router = APIRouter(prefix="/api/navigation", tags=["Navigation Engine"])


@router.post("/route")
def compute_route(
    payload: RouteRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_current_user_optional),
):
    effective_lang = "en" if (user and user.role in ("student", "faculty")) else payload.language
    try:
        return calculate_routes(
            db=db,
            source_id=payload.source_id,
            destination_id=payload.destination_id,
            algo=payload.algo,
            weight_mode=payload.weight_mode,
            congestion=payload.congestion,
            weather=payload.weather,
            time_slot=payload.time_slot,
            language=effective_lang,
            user_id=user.id if user else None,
            role=user.role if user else "visitor",
            record_history=payload.record_history,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/indoor")
def compute_indoor_route(
    payload: IndoorRouteRequest,
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles("student", "faculty", "admin")),
):
    try:
        return calculate_indoor_route(
            db=db,
            building_id=payload.building_id,
            from_id=payload.from_id,
            to_id=payload.to_id,
            mode=payload.mode,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/dsa-trace")
def get_dsa_trace(
    payload: RouteRequest,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
):
    return calculate_dsa_trace(
        db=db,
        source_id=payload.source_id,
        destination_id=payload.destination_id,
        algo=payload.algo,
        weight_mode=payload.weight_mode,
        congestion=payload.congestion,
        weather=payload.weather,
        time_slot=payload.time_slot,
    )
