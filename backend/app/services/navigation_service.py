"""Centralized Navigation Engine Service shared across Visitor, Student, Faculty, Admin & Chatbot."""

from typing import Optional
from sqlalchemy.orm import Session

from ..dsa.campus_graph import CampusGraphEngine, GraphEdge, GraphNode
from ..dsa.indoor_graph import IndoorBuildingEngine
from ..ml.walking_predictor import WalkingTimePredictor
from ..models import Building, CampusEdge, CampusNode, NavigationHistory
from .campus_vocabulary import localize_node_name
from .multilingual_service import TURN_PHRASES, format_duration, localize_step
from .translation_service import prepare_speech_text

_predictor_singleton: Optional[WalkingTimePredictor] = None


def resolve_outdoor_location_id(node_id: Optional[str], valid_nodes: Optional[dict | set] = None) -> str:
    """Resolve logical live origin aliases (e.g. indoor Seminar Hall 2 'F-003') to valid outdoor graph node IDs."""
    raw = (node_id or "").strip().upper()
    if not raw:
        return "F" if (not valid_nodes or "F" in valid_nodes) else next(iter(valid_nodes), "")
    if raw in ("F-003", "F003", "SEMINAR HALL 2"):
        if not valid_nodes or "F" in valid_nodes:
            return "F"
    return (node_id or "").strip()


def get_predictor() -> WalkingTimePredictor:
    global _predictor_singleton
    if _predictor_singleton is None:
        _predictor_singleton = WalkingTimePredictor()
    return _predictor_singleton


def build_graph_from_db(db: Session) -> CampusGraphEngine:
    db_nodes = db.query(CampusNode).order_by(CampusNode.node_num.asc()).all()
    db_edges = db.query(CampusEdge).order_by(CampusEdge.id.asc()).all()

    nodes = [
        GraphNode(
            id=n.id,
            node_num=n.node_num,
            name=n.name,
            category=n.category,
            x_px=n.x_px,
            y_px=n.y_px,
            is_accessible=n.is_accessible,
            is_restricted=n.is_restricted,
        )
        for n in db_nodes
    ]
    edges = [
        GraphEdge(
            id=e.id,
            edge_code=e.edge_code,
            source_id=e.source_id,
            target_id=e.target_id,
            distance_m=e.distance_m,
            pathway_type=e.pathway_type,
            road_name=e.road_name,
            is_one_way=e.is_one_way,
            is_accessible=e.is_accessible,
            is_closed=e.is_closed,
            maintenance_status=e.maintenance_status,
        )
        for e in db_edges
    ]
    return CampusGraphEngine(nodes, edges, get_predictor())


def calculate_routes(
    db: Session,
    source_id: str,
    destination_id: str,
    algo: str = "dijkstra",
    weight_mode: str = "distance",
    congestion: float = 0.0,
    weather: str = "clear",
    time_slot: str = "offpeak",
    language: str = "en",
    user_id: Optional[int] = None,
    role: str = "visitor",
    record_history: bool = True,
) -> dict:
    engine = build_graph_from_db(db)
    source_id = resolve_outdoor_location_id(source_id, engine.nodes)
    if role == "visitor":
        destination_id = resolve_outdoor_location_id(destination_id, engine.nodes)
    if source_id not in engine.nodes or destination_id not in engine.nodes:
        raise ValueError("Invalid source or destination campus location.")
    if source_id == destination_id:
        raise ValueError("Source and destination must be different campus locations.")

    ctx = {
        "algo": algo,
        "weight_mode": weight_mode,
        "congestion": congestion,
        "weather": weather,
        "time_slot": time_slot,
    }
    routes = engine.find_three_routes(source_id, destination_id, ctx)

    src_name = engine.name_of(source_id)
    dst_name = engine.name_of(destination_id)
    src_local = localize_node_name(source_id, src_name, language, for_speech=False)
    dst_local = localize_node_name(destination_id, dst_name, language, for_speech=False)
    src_speech = localize_node_name(source_id, src_name, language, for_speech=True)
    dst_speech = localize_node_name(destination_id, dst_name, language, for_speech=True)
    tr = TURN_PHRASES.get(language, TURN_PHRASES["en"])

    if not routes:
        return {
            "found": False,
            "source_id": source_id,
            "source_name": src_name,
            "destination_id": destination_id,
            "destination_name": dst_name,
            "routes": [],
            "message": tr["no_route"].format(src=src_local, dst=dst_local),
            "ml_benchmark": get_predictor().get_benchmark_summary(),
        }

    for rt in routes:
        for step in rt["directions"]:
            step["localized_text"] = localize_step(step, language, for_speech=False)
            step["speech_text"] = prepare_speech_text(localize_step(step, language, for_speech=True), language)
        rt["formatted_time"] = format_duration(rt["time_sec"], language)
        rt["summary_text"] = tr["route_summary"].format(
            src=src_local,
            dst=dst_local,
            dist=rt["distance_m"],
            time=rt["formatted_time"],
            turns=rt["turns_count"],
        )
        rt["speech_summary"] = prepare_speech_text(
            tr["route_summary"].format(
                src=src_speech,
                dst=dst_speech,
                dist=rt["distance_m"],
                time=rt["formatted_time"],
                turns=rt["turns_count"],
            ),
            language,
        )

    if record_history:
        best = routes[0]
        db.add(
            NavigationHistory(
                user_id=user_id,
                role=role,
                source_id=source_id,
                destination_id=destination_id,
                algorithm=algo,
                weight_mode=weight_mode,
                distance_m=best["distance_m"],
                duration_sec=best["time_sec"],
            )
        )
        db.commit()

    return {
        "found": True,
        "source_id": source_id,
        "source_name": src_name,
        "destination_id": destination_id,
        "destination_name": dst_name,
        "routes": routes,
        "message": routes[0]["summary_text"],
        "ml_benchmark": get_predictor().get_benchmark_summary(),
    }


def calculate_dsa_trace(
    db: Session,
    source_id: str,
    destination_id: str,
    algo: str = "dijkstra",
    weight_mode: str = "distance",
    congestion: float = 0.0,
    weather: str = "clear",
    time_slot: str = "offpeak",
) -> dict:
    engine = build_graph_from_db(db)
    ctx = {
        "algo": algo,
        "weight_mode": weight_mode,
        "congestion": congestion,
        "weather": weather,
        "time_slot": time_slot,
    }
    res = engine.shortest_path(source_id, destination_id, ctx, capture_trace=True)
    return {
        "found": res is not None,
        "source_id": source_id,
        "destination_id": destination_id,
        "algo": algo,
        "weight_mode": weight_mode,
        "total_nodes": len(engine.nodes),
        "total_edges": len(engine.edges),
        "closed_edges": sum(1 for e in engine.edges if not e.is_traversable),
        "result": res,
        "adjacency_list": engine.adjacency_list_payload(),
    }


def calculate_indoor_route(db: Session, building_id: str, from_id: str, to_id: str, mode: str = "auto") -> dict:
    bld = db.query(Building).filter(Building.id == building_id).first()
    if not bld:
        raise ValueError(f"Building '{building_id}' not found")
    eng = IndoorBuildingEngine(bld.id, bld.name, bld.width_px, bld.height_px, bld.floors)
    res = eng.route(from_id, to_id, mode)
    return {
        "building": {
            "id": bld.id,
            "name": bld.name,
            "floors": bld.floors,
            "has_lift": eng.has_lift,
            "rooms": eng.rooms,
        },
        "route": res,
        "comparison": {
            "auto": eng.route(from_id, to_id, "auto"),
            "stairs": eng.route(from_id, to_id, "stairs"),
            "lift": eng.route(from_id, to_id, "lift"),
        },
    }
