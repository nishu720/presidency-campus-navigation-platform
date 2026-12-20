import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
import pytest
from sqlalchemy import inspect, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import sessionmaker
from sqlalchemy.schema import CreateTable

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.config import Settings  # noqa: E402
from app.database import Base, create_engine_for_url, normalize_database_url  # noqa: E402
from app.ml.walking_predictor import WalkingTimePredictor  # noqa: E402
import app.models  # noqa: E402, F401
from export_postgres_backup import export_logical_backup  # noqa: E402
from migrate_sqlite_to_postgres import migrate_database, verify_migration  # noqa: E402


def _make_alembic_cfg(db_url: str, stdout_buf=None) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"), stdout=stdout_buf or sys.stdout)
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def test_database_url_normalization_and_engine_builder():
    assert (
        normalize_database_url("postgres://u:p@host.render.com:5432/campus")
        == "postgresql+psycopg://u:p@host.render.com:5432/campus"
    )
    assert (
        normalize_database_url("postgresql://u:p@host.render.com/campus?sslmode=require")
        == "postgresql+psycopg://u:p@host.render.com/campus?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql+psycopg://u:p@host:5432/campus")
        == "postgresql+psycopg://u:p@host:5432/campus"
    )
    assert normalize_database_url("sqlite:///./campus_connect.db") == "sqlite:///./campus_connect.db"

    pg_engine = create_engine_for_url("postgresql://campus_user:pw@ep-example-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require")
    try:
        assert pg_engine.dialect.name == "postgresql"
        assert pg_engine.driver == "psycopg"
        assert pg_engine.pool._pre_ping is True
        assert pg_engine.pool._recycle == 300
        assert pg_engine.pool.size() == 3
    finally:
        pg_engine.dispose()


def test_postgresql_ddl_and_alembic_offline_sql(capsys):
    dialect = postgresql.dialect()
    compiled_tables = []
    for tbl in Base.metadata.sorted_tables:
        ddl = str(CreateTable(tbl).compile(dialect=dialect))
        assert "AUTOINCREMENT" not in ddl.upper()
        compiled_tables.append(tbl.name)
    assert set(compiled_tables) == {
        "users",
        "password_reset_tokens",
        "campus_nodes",
        "buildings",
        "parking_lots",
        "campus_edges",
        "road_damage_reports",
        "knowledge_entries",
        "navigation_history",
        "favorite_locations",
        "announcements",
        "chatbot_logs",
        "unanswered_queries",
    }

    capsys.readouterr()
    cfg = _make_alembic_cfg("postgresql+psycopg://u:p@localhost:5432/campus_db")
    command.upgrade(cfg, "head", sql=True)
    generated_sql = capsys.readouterr().out
    assert "CREATE TABLE users" in generated_sql
    assert "CREATE TABLE campus_nodes" in generated_sql
    assert "CREATE TABLE password_reset_tokens" in generated_sql
    assert "CREATE TABLE alembic_version" in generated_sql
    assert "TIMESTAMP WITH TIME ZONE" in generated_sql
    assert "AUTOINCREMENT" not in generated_sql


def test_production_postgresql_config_and_ml_model_ready():
    prod_settings = Settings(
        APP_ENV="production",
        DATABASE_URL="postgres://campus_user:secret@dpg-example.singapore-postgres.render.com/presidency_campus_connect",
        JWT_SECRET_KEY="P9v!kR2mQx8Wz4Ct7Yn1Lb6Jd3Hf5Gs0",
        RENDER_EXTERNAL_URL="https://presidency-campus-connect-3d.onrender.com",
    )
    prod_settings.validate_production_security()
    assert normalize_database_url(prod_settings.DATABASE_URL).startswith("postgresql+psycopg://")
    assert prod_settings.cors_origin_list == ["https://presidency-campus-connect-3d.onrender.com"]

    # ML model loads cleanly with pinned scikit-learn==1.7.2
    predictor = WalkingTimePredictor()
    sec = predictor.predict_edge_seconds(120.0, "ave", congestion=20.0, weather="clear", time_slot="offpeak")
    assert sec > 2.0
    assert predictor.get_benchmark_summary()["trained_and_evaluated"] is True


def test_fastapi_app_initializes_with_postgresql_production_env():
    env = os.environ.copy()
    env["APP_ENV"] = "production"
    env["DATABASE_URL"] = "postgres://campus_user:pw@localhost:5432/presidency_campus_connect"
    env["JWT_SECRET_KEY"] = "P9v!kR2mQx8Wz4Ct7Yn1Lb6Jd3Hf5Gs0"
    env["RENDER_EXTERNAL_URL"] = "https://presidency-campus-connect-3d.onrender.com"

    probe = (
        "import json; "
        "from app.main import app; "
        "from app.database import engine; "
        "from app.config import get_settings; "
        "s = get_settings(); s.validate_production_security(); "
        "api_paths = sorted(p for p in app.openapi()['paths'].keys() if p.startswith('/api')); "
        "print(json.dumps({'dialect': engine.dialect.name, 'driver': engine.driver, 'api_routes': len(api_paths), 'has_reset': '/api/auth/request-reset' in api_paths, 'cors': s.cors_origin_list}))"
    )
    res = subprocess.run(
        [sys.executable, "-c", probe],
        cwd=str(BACKEND_DIR),
        env=env,
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(res.stdout.strip().splitlines()[-1])
    assert info["dialect"] == "postgresql"
    assert info["driver"] == "psycopg"
    assert info["api_routes"] >= 20
    assert info["has_reset"] is True
    assert "https://presidency-campus-connect-3d.onrender.com" in info["cors"]


def test_alembic_existing_sqlite_non_destructive_and_repeatable_migration(tmp_path):
    live_db = BACKEND_DIR / "campus_connect.db"
    if not live_db.exists():
        pytest.skip("backend/campus_connect.db not present")

    # 1. Copy original DB; never touch live_db
    src_copy = tmp_path / "source_copy.db"
    existing_clone = tmp_path / "existing_alembic_clone.db"
    target_db = tmp_path / "migrated_target.db"
    shutil.copy2(live_db, src_copy)
    shutil.copy2(live_db, existing_clone)

    # 2. Alembic upgrade head on an already-populated SQLite DB copy must succeed without altering rows
    existing_url = f"sqlite:///{existing_clone.as_posix()}"
    command.upgrade(_make_alembic_cfg(existing_url), "head")
    eng_existing = create_engine_for_url(existing_url)
    try:
        insp = inspect(eng_existing)
        assert insp.has_table("alembic_version")
        assert insp.has_table("password_reset_tokens")
        with eng_existing.connect() as conn:
            assert conn.execute(text("SELECT COUNT(*) FROM campus_nodes")).scalar() == 109
            assert conn.execute(text("SELECT COUNT(*) FROM campus_edges")).scalar() == 129
            assert conn.execute(text("SELECT COUNT(*) FROM users")).scalar() == 3
    finally:
        eng_existing.dispose()

    # 3. Fresh target schema via Alembic -> Dry-run -> Migration Run #1 -> Run #2 (repeatability) -> Verify
    src_url = f"sqlite:///{src_copy.as_posix()}"
    tgt_url = f"sqlite:///{target_db.as_posix()}"
    command.upgrade(_make_alembic_cfg(tgt_url), "head")

    dry = migrate_database(src_url, tgt_url, dry_run=True)
    assert dry["dry_run"] is True
    assert dry["tables"]["campus_nodes"]["source_rows"] == 109

    run1 = migrate_database(src_url, tgt_url)
    assert run1["dry_run"] is False
    assert run1["tables"]["users"]["inserted"] == 3
    assert run1["tables"]["campus_nodes"]["inserted"] == 109
    assert run1["tables"]["campus_edges"]["inserted"] == 129
    assert run1["tables"]["buildings"]["inserted"] == 22
    assert run1["tables"]["parking_lots"]["inserted"] == 6
    assert run1["tables"]["knowledge_entries"]["inserted"] == 14

    # Repeatability: second migration run must insert 0 rows and skip all existing records
    run2 = migrate_database(src_url, tgt_url)
    for tname, stats in run2["tables"].items():
        assert stats["inserted"] == 0, f"Duplicate insert occurred on {tname}"
        assert stats["skipped"] == run1["tables"][tname]["source_rows"]

    report = verify_migration(src_url, tgt_url)
    assert report["passed"] is True
    assert all(report["pk_checks"].values())
    assert all(v == 0 for v in report["fk_orphan_counts"].values())
    assert report["app_queries"]["route_S2W_to_D_dijkstra_found"] is True
    assert report["app_queries"]["route_L_to_LIB_astar_kn_found"] is True
    assert report["app_queries"]["active_admin_present"] is True

    backup_json = tmp_path / "logical_export.json"
    exp = export_logical_backup(tgt_url, backup_json)
    assert backup_json.exists()
    assert exp["row_counts"]["campus_nodes"] == 109
    assert exp["row_counts"]["campus_edges"] == 129
    assert exp["row_counts"]["users"] == 3

    # 4. Also verify --exclude-demo-users preserves all campus data without weak dev users
    prod_target = tmp_path / "prod_no_demo_users.db"
    prod_url = f"sqlite:///{prod_target.as_posix()}"
    command.upgrade(_make_alembic_cfg(prod_url), "head")
    prod_mig = migrate_database(src_url, prod_url, exclude_demo_users=True)
    assert prod_mig["tables"]["users"]["inserted"] == 0
    assert prod_mig["tables"]["campus_nodes"]["inserted"] == 109
    assert prod_mig["tables"]["campus_edges"]["inserted"] == 129
    assert prod_mig["tables"]["navigation_history"]["inserted"] == 59
    prod_ver = verify_migration(src_url, prod_url, exclude_demo_users=True)
    assert prod_ver["passed"] is True
    assert all(v == 0 for v in prod_ver["fk_orphan_counts"].values())
