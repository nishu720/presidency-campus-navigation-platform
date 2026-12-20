"""Repeatable, non-destructive SQLite-to-PostgreSQL migration & verification tool.

Preserves original IDs, foreign-key relationships, and existing target rows.
Safe to re-run repeatedly: skips already-present records by primary key or natural unique key,
resets PostgreSQL serial sequences, and verifies row counts, PKs, FKs, and application queries.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import Base, create_engine_for_url, normalize_database_url  # noqa: E402
from app.models import (  # noqa: E402
    Announcement,
    Building,
    CampusEdge,
    CampusNode,
    ChatbotLog,
    FavoriteLocation,
    KnowledgeEntry,
    NavigationHistory,
    ParkingLot,
    PasswordResetToken,
    RoadDamageReport,
    UnansweredQuery,
    User,
)
from app.services.analytics_service import get_system_monitoring  # noqa: E402
from app.services.navigation_service import calculate_routes  # noqa: E402

# Topological parent-before-child migration order
MIGRATION_MODELS = [
    User,
    CampusNode,
    Building,
    ParkingLot,
    CampusEdge,
    RoadDamageReport,
    KnowledgeEntry,
    NavigationHistory,
    FavoriteLocation,
    Announcement,
    ChatbotLog,
    UnansweredQuery,
    PasswordResetToken,
]

SERIAL_PK_TABLES = [
    "users",
    "campus_edges",
    "road_damage_reports",
    "knowledge_entries",
    "navigation_history",
    "favorite_locations",
    "announcements",
    "chatbot_logs",
    "unanswered_queries",
    "password_reset_tokens",
]


def _coerce_datetime(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.replace(tzinfo=timezone.utc) if val.tzinfo is None else val.astimezone(timezone.utc)
    if isinstance(val, str):
        parsed = datetime.fromisoformat(val)
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
    return val


def _row_to_dict(table, row: Any) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    mapping = row._mapping
    for col in table.columns:
        val = mapping[col.name]
        if col.type.__class__.__name__ == "DateTime" and val is not None:
            val = _coerce_datetime(val)
        out[col.name] = val
    return out


def sync_postgres_sequences(target_engine: Engine) -> Dict[str, int]:
    """Reset PostgreSQL sequences so future inserts after explicit-ID migration never collide."""
    if target_engine.dialect.name != "postgresql":
        return {}
    synced: Dict[str, int] = {}
    with target_engine.begin() as conn:
        for tname in SERIAL_PK_TABLES:
            max_id = conn.execute(text(f"SELECT MAX(id) FROM {tname}")).scalar()
            next_val = int(max_id) if max_id is not None else 1
            is_called = max_id is not None
            conn.execute(
                text(f"SELECT setval(pg_get_serial_sequence('{tname}', 'id'), :val, :called)"),
                {"val": next_val, "called": is_called},
            )
            synced[tname] = next_val
    return synced


DEMO_USERNAMES = {"student", "faculty", "admin"}


def migrate_database(
    source_url: str,
    target_url: str,
    *,
    dry_run: bool = False,
    exclude_demo_users: bool = False,
) -> Dict[str, Any]:
    norm_src = normalize_database_url(source_url)
    norm_tgt = normalize_database_url(target_url)
    if norm_src == norm_tgt:
        raise ValueError("Source and target database URLs must point to distinct databases.")

    src_engine = create_engine_for_url(norm_src)
    tgt_engine = create_engine_for_url(norm_tgt)

    try:
        src_insp = inspect(src_engine)
        if not dry_run:
            Base.metadata.create_all(bind=tgt_engine)
        tgt_insp = inspect(tgt_engine)

        stats: Dict[str, Dict[str, Any]] = {}
        user_id_map: Dict[int, int] = {}
        skipped_user_ids: set[int] = set()
        edge_id_map: Dict[int, int] = {}

        if dry_run:
            with src_engine.connect() as sconn:
                tconn = tgt_engine.connect() if tgt_insp.get_table_names() else None
                try:
                    for model in MIGRATION_MODELS:
                        tbl = model.__table__
                        src_count = sconn.execute(select(func.count()).select_from(tbl)).scalar() if src_insp.has_table(tbl.name) else 0
                        tgt_count = (
                            tconn.execute(select(func.count()).select_from(tbl)).scalar()
                            if tconn is not None and tgt_insp.has_table(tbl.name)
                            else 0
                        )
                        stats[tbl.name] = {"source_rows": int(src_count), "target_before": int(tgt_count), "inserted": 0, "skipped": int(src_count)}
                finally:
                    if tconn is not None:
                        tconn.close()
            return {"dry_run": True, "source_dialect": src_engine.dialect.name, "target_dialect": tgt_engine.dialect.name, "tables": stats, "sequences_synced": {}}

        with src_engine.connect() as sconn, tgt_engine.begin() as tconn:
            for model in MIGRATION_MODELS:
                tbl = model.__table__
                if not src_insp.has_table(tbl.name):
                    stats[tbl.name] = {"source_rows": 0, "inserted": 0, "skipped": 0}
                    continue

                src_rows = [_row_to_dict(tbl, r) for r in sconn.execute(select(tbl)).all()]
                existing_rows = [_row_to_dict(tbl, r) for r in tconn.execute(select(tbl)).all()]

                pk_cols = [c.name for c in tbl.primary_key.columns]
                existing_pks = {tuple(r[c] for c in pk_cols) for r in existing_rows}

                # Lookup indices for natural unique keys to remain idempotent even across pre-existing rows
                user_by_uname = {str(r["username"]).lower(): r["id"] for r in existing_rows} if tbl.name == "users" else {}
                user_by_email = {str(r["email"]).lower(): r["id"] for r in existing_rows} if tbl.name == "users" else {}
                edge_by_code = {str(r["edge_code"]): r["id"] for r in existing_rows} if tbl.name == "campus_edges" else {}
                kb_by_topic = {str(r["topic_key"]): r["id"] for r in existing_rows} if tbl.name == "knowledge_entries" else {}
                fav_by_pair = {(r["user_id"], r["node_id"]) for r in existing_rows} if tbl.name == "favorite_locations" else set()
                token_by_hash = {str(r["token_hash"]) for r in existing_rows} if tbl.name == "password_reset_tokens" else set()
                node_by_num = {r["node_num"]: r["id"] for r in existing_rows} if tbl.name == "campus_nodes" else {}

                to_insert: List[Dict[str, Any]] = []
                skipped = 0

                for rec in src_rows:
                    pk_key = tuple(rec[c] for c in pk_cols)

                    # Remap or unlink user/edge FKs if mapped to pre-existing target records or excluded demo accounts
                    if "user_id" in rec:
                        if rec["user_id"] in skipped_user_ids:
                            rec["user_id"] = None
                        elif rec["user_id"] in user_id_map:
                            rec["user_id"] = user_id_map[rec["user_id"]]
                    if "reported_by" in rec:
                        if rec["reported_by"] in skipped_user_ids:
                            rec["reported_by"] = None
                        elif rec["reported_by"] in user_id_map:
                            rec["reported_by"] = user_id_map[rec["reported_by"]]
                    if "created_by" in rec:
                        if rec["created_by"] in skipped_user_ids:
                            rec["created_by"] = None
                        elif rec["created_by"] in user_id_map:
                            rec["created_by"] = user_id_map[rec["created_by"]]
                    if "edge_id" in rec and rec["edge_id"] in edge_id_map:
                        rec["edge_id"] = edge_id_map[rec["edge_id"]]

                    if tbl.name == "users":
                        uname_low = str(rec["username"]).lower()
                        if exclude_demo_users and uname_low in DEMO_USERNAMES:
                            skipped_user_ids.add(rec["id"])
                            skipped += 1
                            continue
                        existing_uid = user_by_uname.get(uname_low) or user_by_email.get(str(rec["email"]).lower())
                        if pk_key in existing_pks or existing_uid is not None:
                            if existing_uid is not None:
                                user_id_map[rec["id"]] = existing_uid
                            skipped += 1
                            continue
                        user_id_map[rec["id"]] = rec["id"]

                    elif tbl.name == "campus_nodes":
                        if pk_key in existing_pks or rec["node_num"] in node_by_num:
                            skipped += 1
                            continue

                    elif tbl.name == "campus_edges":
                        existing_eid = edge_by_code.get(str(rec["edge_code"]))
                        if pk_key in existing_pks or existing_eid is not None:
                            if existing_eid is not None:
                                edge_id_map[rec["id"]] = existing_eid
                            skipped += 1
                            continue
                        edge_id_map[rec["id"]] = rec["id"]

                    elif tbl.name == "knowledge_entries":
                        if pk_key in existing_pks or str(rec["topic_key"]) in kb_by_topic:
                            skipped += 1
                            continue

                    elif tbl.name == "favorite_locations":
                        if rec["user_id"] is None or pk_key in existing_pks or (rec["user_id"], rec["node_id"]) in fav_by_pair:
                            skipped += 1
                            continue

                    elif tbl.name == "password_reset_tokens":
                        if rec["user_id"] is None or pk_key in existing_pks or str(rec["token_hash"]) in token_by_hash:
                            skipped += 1
                            continue

                    else:
                        if pk_key in existing_pks:
                            skipped += 1
                            continue

                    to_insert.append(rec)
                    existing_pks.add(pk_key)

                if to_insert:
                    tconn.execute(tbl.insert(), to_insert)

                stats[tbl.name] = {
                    "source_rows": len(src_rows),
                    "inserted": len(to_insert),
                    "skipped": skipped,
                }

        synced = sync_postgres_sequences(tgt_engine)
        return {
            "dry_run": False,
            "source_dialect": src_engine.dialect.name,
            "target_dialect": tgt_engine.dialect.name,
            "tables": stats,
            "sequences_synced": synced,
        }
    finally:
        src_engine.dispose()
        tgt_engine.dispose()


def verify_migration(source_url: str, target_url: str, *, exclude_demo_users: bool = False) -> Dict[str, Any]:
    """Verify row counts, primary keys, foreign key integrity, and core application queries."""
    norm_src = normalize_database_url(source_url)
    norm_tgt = normalize_database_url(target_url)

    src_engine = create_engine_for_url(norm_src)
    tgt_engine = create_engine_for_url(norm_tgt)
    try:
        src_insp = inspect(src_engine)
        row_checks: Dict[str, Dict[str, Any]] = {}
        pk_checks: Dict[str, bool] = {}

        with src_engine.connect() as sconn, tgt_engine.connect() as tconn:
            for model in MIGRATION_MODELS:
                tbl = model.__table__
                s_rows = sconn.execute(select(tbl)).all() if src_insp.has_table(tbl.name) else []
                t_rows = tconn.execute(select(tbl)).all()

                pk_cols = [c.name for c in tbl.primary_key.columns]
                s_pks = {tuple(r._mapping[c] for c in pk_cols) for r in s_rows}
                t_pks = {tuple(r._mapping[c] for c in pk_cols) for r in t_rows}

                user_dependent_only = tbl.name in ("users", "favorite_locations", "password_reset_tokens")
                expected_min = 0 if (exclude_demo_users and user_dependent_only) else len(s_rows)
                row_checks[tbl.name] = {
                    "source_count": len(s_rows),
                    "target_count": len(t_rows),
                    "counts_preserved": len(t_rows) >= expected_min,
                    "exact_match": len(t_rows) == len(s_rows),
                }
                pk_checks[tbl.name] = True if (exclude_demo_users and user_dependent_only) else s_pks.issubset(t_pks)

            # Verify every FK edge in target database has 0 orphan rows
            fk_checks = {
                "buildings.id->campus_nodes.id": tconn.execute(text("SELECT COUNT(*) FROM buildings b LEFT JOIN campus_nodes n ON b.id = n.id WHERE n.id IS NULL")).scalar(),
                "parking_lots.id->campus_nodes.id": tconn.execute(text("SELECT COUNT(*) FROM parking_lots p LEFT JOIN campus_nodes n ON p.id = n.id WHERE n.id IS NULL")).scalar(),
                "campus_edges.source_id->campus_nodes.id": tconn.execute(text("SELECT COUNT(*) FROM campus_edges e LEFT JOIN campus_nodes n ON e.source_id = n.id WHERE n.id IS NULL")).scalar(),
                "campus_edges.target_id->campus_nodes.id": tconn.execute(text("SELECT COUNT(*) FROM campus_edges e LEFT JOIN campus_nodes n ON e.target_id = n.id WHERE n.id IS NULL")).scalar(),
                "road_damage_reports.edge_id->campus_edges.id": tconn.execute(text("SELECT COUNT(*) FROM road_damage_reports r LEFT JOIN campus_edges e ON r.edge_id = e.id WHERE e.id IS NULL")).scalar(),
                "road_damage_reports.reported_by->users.id": tconn.execute(text("SELECT COUNT(*) FROM road_damage_reports r LEFT JOIN users u ON r.reported_by = u.id WHERE r.reported_by IS NOT NULL AND u.id IS NULL")).scalar(),
                "knowledge_entries.node_id->campus_nodes.id": tconn.execute(text("SELECT COUNT(*) FROM knowledge_entries k LEFT JOIN campus_nodes n ON k.node_id = n.id WHERE k.node_id IS NOT NULL AND n.id IS NULL")).scalar(),
                "favorite_locations.user_id->users.id": tconn.execute(text("SELECT COUNT(*) FROM favorite_locations f LEFT JOIN users u ON f.user_id = u.id WHERE u.id IS NULL")).scalar(),
                "favorite_locations.node_id->campus_nodes.id": tconn.execute(text("SELECT COUNT(*) FROM favorite_locations f LEFT JOIN campus_nodes n ON f.node_id = n.id WHERE n.id IS NULL")).scalar(),
                "announcements.created_by->users.id": tconn.execute(text("SELECT COUNT(*) FROM announcements a LEFT JOIN users u ON a.created_by = u.id WHERE a.created_by IS NOT NULL AND u.id IS NULL")).scalar(),
                "chatbot_logs.user_id->users.id": tconn.execute(text("SELECT COUNT(*) FROM chatbot_logs c LEFT JOIN users u ON c.user_id = u.id WHERE c.user_id IS NOT NULL AND u.id IS NULL")).scalar(),
                "navigation_history.user_id->users.id": tconn.execute(text("SELECT COUNT(*) FROM navigation_history h LEFT JOIN users u ON h.user_id = u.id WHERE h.user_id IS NOT NULL AND u.id IS NULL")).scalar(),
                "password_reset_tokens.user_id->users.id": tconn.execute(text("SELECT COUNT(*) FROM password_reset_tokens p LEFT JOIN users u ON p.user_id = u.id WHERE u.id IS NULL")).scalar(),
            }

        # Application-level read-only ORM & DSA verification queries against target
        TgtSession = sessionmaker(bind=tgt_engine, autoflush=False, autocommit=False)
        db = TgtSession()
        try:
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
            admin_exists = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).count() >= 1
            kb_count = db.query(KnowledgeEntry).count()
        finally:
            db.close()

        app_queries = {
            "monitoring_status": monitoring["system_status"],
            "monitoring_nodes": monitoring["total_nodes"],
            "monitoring_edges": monitoring["total_edges"],
            "active_admin_present": admin_exists,
            "kb_entries_count": kb_count,
            "route_S2W_to_D_dijkstra_found": dijkstra_res["found"],
            "route_S2W_to_D_distance_m": dijkstra_res["routes"][0]["distance_m"] if dijkstra_res["found"] else None,
            "route_L_to_LIB_astar_kn_found": astar_res["found"],
            "route_L_to_LIB_alternatives": len(astar_res["routes"]),
        }

        all_counts_ok = all(v["counts_preserved"] for v in row_checks.values())
        all_pks_ok = all(pk_checks.values())
        all_fks_ok = all(int(v or 0) == 0 for v in fk_checks.values())
        all_queries_ok = (
            dijkstra_res["found"]
            and astar_res["found"]
            and (admin_exists or exclude_demo_users)
            and kb_count >= 14
            and monitoring["total_nodes"] >= 109
            and monitoring["total_edges"] >= 129
        )

        return {
            "verified_at_utc": datetime.now(timezone.utc).isoformat(),
            "passed": bool(all_counts_ok and all_pks_ok and all_fks_ok and all_queries_ok),
            "row_checks": row_checks,
            "pk_checks": pk_checks,
            "fk_orphan_counts": fk_checks,
            "app_queries": app_queries,
        }
    finally:
        src_engine.dispose()
        tgt_engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Migrate Campus Connect 3D SQLite DB to PostgreSQL safely.")
    parser.add_argument("--source", required=True, help="Source SQLAlchemy/SQLite URL (e.g. sqlite:///./campus_connect.db)")
    parser.add_argument("--target", default=os.environ.get("DATABASE_URL", ""), help="Target DATABASE_URL")
    parser.add_argument("--dry-run", action="store_true", help="Inspect without writing")
    parser.add_argument("--exclude-demo-users", action="store_true", help="Skip pre-seeded student/faculty/admin demo accounts so production INITIAL_ADMIN_* handles admin creation cleanly")
    parser.add_argument("--verify-only", action="store_true", help="Skip inserts and run verification checks only")
    parser.add_argument("--report", default="", help="Optional JSON output report file path")
    args = parser.parse_args()

    if not args.target:
        print("ERROR: --target or DATABASE_URL environment variable is required.", file=sys.stderr)
        return 2

    output: Dict[str, Any] = {}
    if not args.verify_only:
        output["migration"] = migrate_database(
            args.source,
            args.target,
            dry_run=args.dry_run,
            exclude_demo_users=args.exclude_demo_users,
        )
    if not args.dry_run:
        output["verification"] = verify_migration(
            args.source,
            args.target,
            exclude_demo_users=args.exclude_demo_users,
        )

    text_out = json.dumps(output, indent=2)
    print(text_out)
    if args.report:
        Path(args.report).write_text(text_out, encoding="utf-8")

    if "verification" in output and not output["verification"]["passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
