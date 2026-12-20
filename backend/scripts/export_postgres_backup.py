"""Read-only logical JSON export for PostgreSQL/SQLite backups without requiring local pg_dump."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List

from sqlalchemy import inspect, select

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.path.insert(0, str(BACKEND_ROOT / "scripts"))

from app.database import create_engine_for_url, normalize_database_url  # noqa: E402
from migrate_sqlite_to_postgres import MIGRATION_MODELS  # noqa: E402


def _json_safe(val: Any) -> Any:
    if isinstance(val, datetime):
        return val.isoformat()
    return val


def export_logical_backup(database_url: str, output_path: Path) -> Dict[str, Any]:
    norm_url = normalize_database_url(database_url)
    engine = create_engine_for_url(norm_url)
    try:
        insp = inspect(engine)
        tables_dump: Dict[str, List[Dict[str, Any]]] = {}
        row_counts: Dict[str, int] = {}

        with engine.connect() as conn:
            for model in MIGRATION_MODELS:
                tbl = model.__table__
                if not insp.has_table(tbl.name):
                    tables_dump[tbl.name] = []
                    row_counts[tbl.name] = 0
                    continue
                rows = conn.execute(select(tbl)).all()
                records = [{col.name: _json_safe(r._mapping[col.name]) for col in tbl.columns} for r in rows]
                tables_dump[tbl.name] = records
                row_counts[tbl.name] = len(records)

        payload = {
            "exported_at_utc": datetime.now(timezone.utc).isoformat(),
            "dialect": engine.dialect.name,
            "row_counts": row_counts,
            "tables": tables_dump,
        }
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"output_path": str(output_path), "dialect": engine.dialect.name, "row_counts": row_counts}
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Export logical JSON backup from PostgreSQL/SQLite database.")
    parser.add_argument("--target", default=os.environ.get("DATABASE_URL", ""), help="Database URL to export (defaults to DATABASE_URL env)")
    parser.add_argument("--out", required=True, help="Output JSON backup path (store outside repo!)")
    args = parser.parse_args()

    if not args.target:
        print("ERROR: --target or DATABASE_URL is required.", file=sys.stderr)
        return 2
    summary = export_logical_backup(args.target, Path(args.out))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
