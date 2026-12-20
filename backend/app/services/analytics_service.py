"""Real database-backed analytics & monitoring metrics for Admin Control Centre."""

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..models import (
    CampusEdge,
    CampusNode,
    ChatbotLog,
    NavigationHistory,
    RoadDamageReport,
    UnansweredQuery,
    User,
)


def get_system_monitoring(db: Session) -> dict:
    total_users = db.query(User).count()
    users_by_role = {
        role: count
        for role, count in db.query(User.role, func.count(User.id)).group_by(User.role).all()
    }
    total_nodes = db.query(CampusNode).count()
    named_nodes = db.query(CampusNode).filter(CampusNode.name.isnot(None)).count()
    total_edges = db.query(CampusEdge).count()
    closed_edges = db.query(CampusEdge).filter(CampusEdge.is_closed.is_(True)).count()
    damaged_edges = (
        db.query(CampusEdge)
        .filter(CampusEdge.maintenance_status.in_(["damaged", "maintenance", "restricted"]))
        .count()
    )
    open_damage_reports = (
        db.query(RoadDamageReport)
        .filter(RoadDamageReport.status != "repaired")
        .count()
    )
    total_nav_requests = db.query(NavigationHistory).count()
    total_chatbot_queries = db.query(ChatbotLog).count()
    unanswered_open = db.query(UnansweredQuery).filter(UnansweredQuery.resolved.is_(False)).count()

    # Popular destinations from actual navigation_history rows
    node_names = {n.id: (n.name or n.id) for n in db.query(CampusNode).all()}
    pop_rows = (
        db.query(NavigationHistory.destination_id, func.count(NavigationHistory.id).label("cnt"))
        .group_by(NavigationHistory.destination_id)
        .order_by(func.count(NavigationHistory.id).desc())
        .limit(8)
        .all()
    )
    popular_destinations = [
        {"node_id": nid, "name": node_names.get(nid, nid), "count": cnt}
        for nid, cnt in pop_rows
    ]

    # Frequently searched from chatbot_logs
    recent_chat = db.query(ChatbotLog).order_by(ChatbotLog.created_at.desc()).limit(10).all()

    return {
        "system_status": "operational",
        "total_users": total_users,
        "users_by_role": users_by_role,
        "total_nodes": total_nodes,
        "named_locations": named_nodes,
        "total_edges": total_edges,
        "closed_pathways": closed_edges,
        "damaged_pathways": damaged_edges,
        "open_damage_reports": open_damage_reports,
        "navigation_requests": total_nav_requests,
        "chatbot_usage": total_chatbot_queries,
        "unanswered_queries_open": unanswered_open,
        "popular_destinations": popular_destinations,
        "recent_chatbot_logs": [
            {
                "id": c.id,
                "role": c.role,
                "language": c.language,
                "query_text": c.query_text,
                "detected_intent": c.detected_intent,
                "was_answered": c.was_answered,
                "created_at": c.created_at.isoformat(),
            }
            for c in recent_chat
        ],
    }
