import os
import shutil
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
sys.path.insert(0, str(BACKEND_DIR / "scripts"))

TEST_DB = BACKEND_DIR / "test_admin_bootstrap_e2b.db"
if TEST_DB.exists():
    TEST_DB.unlink()

# Set DATABASE_URL BEFORE importing any app.* module so app.database binds strictly to TEST_DB!
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from bootstrap_admin import BootstrapError, create_initial_admin  # noqa: E402
from migrate_sqlite_to_postgres import migrate_database  # noqa: E402
from verify_neon_db import verify_production_database  # noqa: E402

SRC_DB = BACKEND_DIR / "campus_connect.db"
if SRC_DB.exists():
    _tgt_url = f"sqlite:///{TEST_DB.as_posix()}"
    _cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    _cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    _cfg.set_main_option("sqlalchemy.url", _tgt_url)
    command.upgrade(_cfg, "head")
    migrate_database(f"sqlite:///{SRC_DB.as_posix()}", _tgt_url, exclude_demo_users=True)


def test_bootstrap_admin_guards_rbac_and_favorite_locations(monkeypatch):
    if not SRC_DB.exists():
        pytest.skip("backend/campus_connect.db not present")

    tgt_url = f"sqlite:///{TEST_DB.as_posix()}"

    # 1. Confirm pre-bootstrap migrated state has zero users and zero demo favorites
    pre = verify_production_database(tgt_url)
    assert pre["checks"]["active_admin_present"] is False
    assert pre["checks"]["favorite_locations_count"] == 0
    assert pre["row_counts"]["users"] == 0
    assert pre["passed"] is False

    # 2. Reject weak/reserved passwords & invalid inputs
    with pytest.raises(BootstrapError, match="password"):
        create_initial_admin(
            tgt_url,
            username="pu_admin_test",
            email="ops-admin@presidencyuniversity.in",
            full_name="Ops Admin",
            password="Admin@123",
        )
    with pytest.raises(BootstrapError, match="Reserved"):
        create_initial_admin(
            tgt_url,
            username="student",
            email="ops-admin@presidencyuniversity.in",
            full_name="Ops Admin",
            password="VeryStrongPass#2026",
        )

    # 3. Create initial production admin securely
    res = create_initial_admin(
        tgt_url,
        username="pu_prod_admin",
        email="ops-admin@presidencyuniversity.in",
        full_name="Presidency Operations Admin",
        password="CampusProdAdmin#2026",
    )
    assert res["created"] is True
    assert res["role"] == "admin"
    assert res["total_users"] == 1
    assert res["favorite_locations_count"] == 0

    # 4. Duplicate admin creation must be refused
    with pytest.raises(BootstrapError, match="already exist"):
        create_initial_admin(
            tgt_url,
            username="second_admin",
            email="second@presidencyuniversity.in",
            full_name="Second Admin",
            password="AnotherStrongPass#2026",
        )

    # 5. Verify production FastAPI startup preserves counts & never restores demo users/favorites
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "Q7x!Lm2pNv9Kz4Wd8Rc5Yb1Jf6Hg3Ts0")
    monkeypatch.setenv("INITIAL_ADMIN_USERNAME", "")
    monkeypatch.setenv("INITIAL_ADMIN_EMAIL", "")
    monkeypatch.setenv("INITIAL_ADMIN_PASSWORD", "")

    from app.config import get_settings  # noqa: E402
    from app.database import engine  # noqa: E402
    from app.main import app  # noqa: E402
    from app.rate_limit import reset_all_rate_limiters  # noqa: E402

    get_settings.cache_clear()
    reset_all_rate_limiters()

    try:
        with TestClient(app) as client:
            # Verify visitor unauthenticated access works, protected routes reject 401
            assert client.get("/api/campus/graph").status_code == 200
            assert client.get("/api/admin/monitoring").status_code == 401
            assert client.get("/api/user/dashboard").status_code == 401

            # Verify excluded demo admin/student cannot sign in
            assert client.post("/api/auth/login", json={"identifier": "admin", "password": "Admin@123"}).status_code == 401
            assert client.post("/api/auth/login", json={"identifier": "student", "password": "Student@123"}).status_code == 401

            # New production admin authenticates & reaches admin-only functions
            adm_login = client.post(
                "/api/auth/login",
                json={"identifier": "pu_prod_admin", "password": "CampusProdAdmin#2026", "expected_role": "admin"},
            )
            assert adm_login.status_code == 200
            adm_hdr = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}
            mon = client.get("/api/admin/monitoring", headers=adm_hdr)
            assert mon.status_code == 200
            assert mon.json()["total_users"] == 1
            assert client.post(
                "/api/navigation/dsa-trace",
                headers=adm_hdr,
                json={"source_id": "S2W", "destination_id": "D"},
            ).status_code == 200

            # Task 7: Missing demo favorites are NOT recreated; new admin manages own favorites cleanly
            dash = client.get("/api/user/dashboard", headers=adm_hdr)
            assert dash.status_code == 200
            assert dash.json()["favorites"] == []

            add_fav = client.post("/api/user/favorites", headers=adm_hdr, json={"node_id": "LIB", "label": "Central Library"})
            assert add_fav.status_code == 201
            dash2 = client.get("/api/user/dashboard", headers=adm_hdr)
            assert len(dash2.json()["favorites"]) == 1
            assert dash2.json()["favorites"][0]["node_id"] == "LIB"
            assert client.delete("/api/user/favorites/LIB", headers=adm_hdr).status_code == 200
            assert client.get("/api/user/dashboard", headers=adm_hdr).json()["favorites"] == []

            # Task 6: Self-registered student & faculty remain restricted from admin operations
            stu_reg = client.post(
                "/api/auth/register",
                json={
                    "username": "e2b_student",
                    "email": "e2b_stu@presidencyuniversity.in",
                    "full_name": "E2B Student",
                    "password": "StudentStrong99",
                    "role": "student",
                },
            )
            assert stu_reg.status_code == 201
            stu_hdr = {"Authorization": f"Bearer {stu_reg.json()['access_token']}"}
            assert client.get("/api/user/dashboard", headers=stu_hdr).status_code == 200
            assert client.get("/api/admin/monitoring", headers=stu_hdr).status_code == 403
            assert client.post("/api/navigation/dsa-trace", headers=stu_hdr, json={"source_id": "MG", "destination_id": "D"}).status_code == 403

            fac_reg = client.post(
                "/api/auth/register",
                json={
                    "username": "e2b_faculty",
                    "email": "e2b_fac@presidencyuniversity.in",
                    "full_name": "E2B Faculty",
                    "password": "FacultyStrong99",
                    "role": "faculty",
                },
            )
            assert fac_reg.status_code == 201
            fac_hdr = {"Authorization": f"Bearer {fac_reg.json()['access_token']}"}
            assert client.get("/api/user/dashboard", headers=fac_hdr).status_code == 200
            assert client.get("/api/admin/users", headers=fac_hdr).status_code == 403
    finally:
        engine.dispose()
        get_settings.cache_clear()
        reset_all_rate_limiters()
        if TEST_DB.exists():
            TEST_DB.unlink()


def test_verify_production_database_passes_after_bootstrap(tmp_path):
    if not SRC_DB.exists():
        pytest.skip("backend/campus_connect.db not present")

    isolated = tmp_path / "neon_clone_check.db"
    tgt_url = f"sqlite:///{isolated.as_posix()}"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    cfg.set_main_option("sqlalchemy.url", tgt_url)
    command.upgrade(cfg, "head")
    migrate_database(f"sqlite:///{SRC_DB.as_posix()}", tgt_url, exclude_demo_users=True)

    create_initial_admin(
        tgt_url,
        username="pu_prod_admin",
        email="ops-admin@presidencyuniversity.in",
        full_name="Presidency Operations Admin",
        password="CampusProdAdmin#2026",
    )
    ver = verify_production_database(tgt_url)
    assert ver["passed"] is True
    assert ver["alembic_version"] == "20261220_0001"
    assert ver["checks"]["active_admin_present"] is True
    assert ver["checks"]["admin_password_hashes_valid"] is True
    assert ver["checks"]["favorite_locations_count"] == 0
    assert ver["checks"]["excluded_demo_student_faculty_count"] == 0
    assert ver["app_queries"]["route_S2W_to_D_dijkstra_found"] is True
    assert ver["app_queries"]["route_L_to_LIB_astar_kn_found"] is True
