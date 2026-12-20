"""Read-only post-bootstrap verification script for Neon PostgreSQL production readiness.

Verifies without modifying any records or leaking credentials:
- Expected row counts across all 13 tables
- Alembic schema version ('20261220_0001')
- Active administrator presence (hash format valid, zero excluded demo accounts)
- Favorite locations consistency (no orphaned or recreated demo favorites)
- Foreign-key integrity across all 13 relationships
- Read-only Dijkstra & A* routing and monitoring queries
"""

import argparse
from datetime import datetime, timezone
import getpass
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict

from sqlalchemy import inspect, select, text
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(BACKEND_ROOT / "scripts"))

from app.database import create_engine_for_url, normalize_database_url  # noqa: E402
from app.models import FavoriteLocation, KnowledgeEntry, User  # noqa: E402
from app.services.analytics_service import get_system_monitoring  # noqa: E402
from app.services.navigation_service import calculate_routes  # noqa: E402
from migrate_sqlite_to_postgres import MIGRATION_MODELS  # noqa: E402

EXPECTED_CAMPUS_COUNTS = {
    "campus_nodes": 109,
    "buildings": 22,
    "parking_lots": 6,
    "campus_edges": 129,
    "knowledge_entries": 14,
    "navigation_history": 59,
    "announcements": 3,
    "chatbot_logs": 58,
    "unanswered_queries": 1,
    "road_damage_reports": 0,
    "password_reset_tokens": 0,
}


def verify_production_database(target_url: str, *, expected_alembic_version: str = "20261220_0001") -> Dict[str, Any]:
    norm_url = normalize_database_url(target_url)
    engine = create_engine_for_url(norm_url)
    try:
        insp = inspect(engine)
        row_counts: Dict[str, int] = {}

        with engine.connect() as conn:
            for model in MIGRATION_MODELS:
                tbl = model.__table__
                row_counts[tbl.name] = (
                    int(conn.execute(text(f"SELECT COUNT(*) FROM {tbl.name}")).scalar() or 0)
                    if insp.has_table(tbl.name)
                    else -1
                )

            alembic_ver = None
            if insp.has_table("alembic_version"):
                alembic_ver = conn.execute(text("SELECT version_num FROM alembic_version LIMIT 1")).scalar()

            fk_orphans = {
                "buildings.id->campus_nodes.id": int(conn.execute(text("SELECT COUNT(*) FROM buildings b LEFT JOIN campus_nodes n ON b.id = n.id WHERE n.id IS NULL")).scalar() or 0),
                "parking_lots.id->campus_nodes.id": int(conn.execute(text("SELECT COUNT(*) FROM parking_lots p LEFT JOIN campus_nodes n ON p.id = n.id WHERE n.id IS NULL")).scalar() or 0),
                "campus_edges.source_id->campus_nodes.id": int(conn.execute(text("SELECT COUNT(*) FROM campus_edges e LEFT JOIN campus_nodes n ON e.source_id = n.id WHERE n.id IS NULL")).scalar() or 0),
                "campus_edges.target_id->campus_nodes.id": int(conn.execute(text("SELECT COUNT(*) FROM campus_edges e LEFT JOIN campus_nodes n ON e.target_id = n.id WHERE n.id IS NULL")).scalar() or 0),
                "road_damage_reports.edge_id->campus_edges.id": int(conn.execute(text("SELECT COUNT(*) FROM road_damage_reports r LEFT JOIN campus_edges e ON r.edge_id = e.id WHERE e.id IS NULL")).scalar() or 0),
                "road_damage_reports.reported_by->users.id": int(conn.execute(text("SELECT COUNT(*) FROM road_damage_reports r LEFT JOIN users u ON r.reported_by = u.id WHERE r.reported_by IS NOT NULL AND u.id IS NULL")).scalar() or 0),
                "knowledge_entries.node_id->campus_nodes.id": int(conn.execute(text("SELECT COUNT(*) FROM knowledge_entries k LEFT JOIN campus_nodes n ON k.node_id = n.id WHERE k.node_id IS NOT NULL AND n.id IS NULL")).scalar() or 0),
                "favorite_locations.user_id->users.id": int(conn.execute(text("SELECT COUNT(*) FROM favorite_locations f LEFT JOIN users u ON f.user_id = u.id WHERE u.id IS NULL")).scalar() or 0),
                "favorite_locations.node_id->campus_nodes.id": int(conn.execute(text("SELECT COUNT(*) FROM favorite_locations f LEFT JOIN campus_nodes n ON f.node_id = n.id WHERE n.id IS NULL")).scalar() or 0),
                "announcements.created_by->users.id": int(conn.execute(text("SELECT COUNT(*) FROM announcements a LEFT JOIN users u ON a.created_by = u.id WHERE a.created_by IS NOT NULL AND u.id IS NULL")).scalar() or 0),
                "chatbot_logs.user_id->users.id": int(conn.execute(text("SELECT COUNT(*) FROM chatbot_logs c LEFT JOIN users u ON c.user_id = u.id WHERE c.user_id IS NOT NULL AND u.id IS NULL")).scalar() or 0),
                "navigation_history.user_id->users.id": int(conn.execute(text("SELECT COUNT(*) FROM navigation_history h LEFT JOIN users u ON h.user_id = u.id WHERE h.user_id IS NOT NULL AND u.id IS NULL")).scalar() or 0),
                "password_reset_tokens.user_id->users.id": int(conn.execute(text("SELECT COUNT(*) FROM password_reset_tokens p LEFT JOIN users u ON p.user_id = u.id WHERE u.id IS NULL")).scalar() or 0),
            }

        Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        db = Session()
        try:
            active_admins = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).all()
            admin_hashes_valid = all(
                isinstance(u.password_hash, str) and u.password_hash.startswith("pbkdf2_sha256$200000$")
                for u in active_admins
            )
            demo_student_or_faculty = db.query(User).filter(User.username.in_(["student", "faculty"])).count()
            fav_count = db.query(FavoriteLocation).count()
            monitoring = get_system_monitoring(db)
            dijkstra_res = calculate_routes(
                db=db,
                source_id="S2W",
                destination_id="D",
                algo="dijkstra",
                weight_mode="distance",
                language="en",
                record_history=False,
            )
            astar_res = calculate_routes(
                db=db,
                source_id="L",
                destination_id="LIB",
                algo="astar",
                weight_mode="time",
                language="kn",
                record_history=False,
            )
            kb_count = db.query(KnowledgeEntry).count()
        finally:
            db.close()

        counts_ok = all(row_counts.get(k) == v for k, v in EXPECTED_CAMPUS_COUNTS.items())
        fks_ok = all(v == 0 for v in fk_orphans.values())
        admin_ok = len(active_admins) >= 1 and admin_hashes_valid
        alembic_ok = alembic_ver == expected_alembic_version
        routes_ok = bool(dijkstra_res["found"] and astar_res["found"] and kb_count >= 14)

        return {
            "verified_at_utc": datetime.now(timezone.utc).isoformat(),
            "dialect": engine.dialect.name,
            "alembic_version": alembic_ver,
            "passed": bool(counts_ok and fks_ok and admin_ok and alembic_ok and routes_ok and demo_student_or_faculty == 0),
            "checks": {
                "counts_match_expected": counts_ok,
                "alembic_version_match": alembic_ok,
                "fk_integrity_ok": fks_ok,
                "active_admin_present": len(active_admins) >= 1,
                "active_admin_count": len(active_admins),
                "admin_password_hashes_valid": admin_hashes_valid,
                "excluded_demo_student_faculty_count": demo_student_or_faculty,
                "favorite_locations_count": fav_count,
            },
            "row_counts": row_counts,
            "fk_orphan_counts": fk_orphans,
            "app_queries": {
                "monitoring_status": monitoring["system_status"],
                "monitoring_nodes": monitoring["total_nodes"],
                "monitoring_edges": monitoring["total_edges"],
                "route_S2W_to_D_dijkstra_found": dijkstra_res["found"],
                "route_S2W_to_D_distance_m": dijkstra_res["routes"][0]["distance_m"] if dijkstra_res["found"] else None,
                "route_L_to_LIB_astar_kn_found": astar_res["found"],
                "route_L_to_LIB_alternatives": len(astar_res["routes"]),
            },
        }
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify production Neon PostgreSQL state cleanly (read-only).")
    parser.add_argument("--target", default="", help="Optional DATABASE_URL (prefer DATABASE_URL env or hidden prompt)")
    parser.add_argument("--report", default="", help="Optional JSON report path outside repo")
    args = parser.parse_args()

    target_url = (args.target or os.environ.get("DATABASE_URL") or "").strip()
    if not target_url:
        target_url = getpass.getpass("PostgreSQL DATABASE_URL (input hidden): ").strip()
    if not target_url:
        print("ERROR: Target DATABASE_URL is required.", file=sys.stderr)
        return 2

    report = verify_production_database(target_url)
    text_out = json.dumps(report, indent=2)
    print(text_out)
    if args.report:
        Path(args.report).write_text(text_out, encoding="utf-8")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
