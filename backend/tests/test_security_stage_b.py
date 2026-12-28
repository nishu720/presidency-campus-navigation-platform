import hashlib
import logging
import os
import re
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

TEST_DB = BACKEND_DIR / "test_security_stage_b.db"
if TEST_DB.exists():
    TEST_DB.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"

from app.auth import hash_password  # noqa: E402
from app.config import Settings, get_settings  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import PasswordResetToken, User  # noqa: E402
from app.rate_limit import reset_all_rate_limiters  # noqa: E402
from app.seed_data import seed_database  # noqa: E402


@pytest.fixture(scope="module")
def client():
    reset_all_rate_limiters()
    with TestClient(app) as c:
        yield c
    reset_all_rate_limiters()
    engine.dispose()
    if TEST_DB.exists():
        TEST_DB.unlink()


@pytest.fixture(autouse=True)
def _clean_limiters():
    reset_all_rate_limiters()
    yield
    reset_all_rate_limiters()


def _login(client, identifier, password, expected_role=None):
    return client.post(
        "/api/auth/login",
        json={"identifier": identifier, "password": password, "expected_role": expected_role},
    )


def test_production_config_validation():
    # Default/weak secret must fail in production
    weak = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="presidency-campus-connect-3d-dev-secret-key-change-in-prod-2026",
    )
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        weak.validate_production_security()

    short = Settings(APP_ENV="production", JWT_SECRET_KEY="short-secret")
    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        short.validate_production_security()

    wildcard_cors = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="X" * 48,
        CORS_ORIGINS="https://campus.example.com, *",
    )
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        wildcard_cors.validate_production_security()

    # Valid production configuration strips localhost dev fallback when unchanged and includes Render URL
    valid = Settings(
        APP_ENV="production",
        JWT_SECRET_KEY="R7m!kP9xQ2vL8nZ4wC6yB3tN5jH8sF1d",
        RENDER_EXTERNAL_URL="https://campus-connect-3d.onrender.com/",
    )
    valid.validate_production_security()
    assert valid.cors_origin_list == ["https://campus-connect-3d.onrender.com"]


def test_production_seeding_never_creates_demo_passwords(tmp_path, monkeypatch):
    prod_db = tmp_path / "prod_seed_test.db"
    eng = create_engine(f"sqlite:///{prod_db.as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    LocalSession = sessionmaker(bind=eng, autoflush=False, autocommit=False)

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", "A9z!Lp3mQx8Wc2Vr7Nt5Yb1Kj6Hd4Gf0")
    monkeypatch.setenv("INITIAL_ADMIN_USERNAME", "")
    monkeypatch.setenv("INITIAL_ADMIN_EMAIL", "")
    monkeypatch.setenv("INITIAL_ADMIN_PASSWORD", "")
    get_settings.cache_clear()

    db = LocalSession()
    try:
        seed_database(db)
        assert db.query(User).count() == 0

        # Configure explicit env bootstrap admin
        monkeypatch.setenv("INITIAL_ADMIN_USERNAME", "pu_admin")
        monkeypatch.setenv("INITIAL_ADMIN_EMAIL", "admin-ops@presidencyuniversity.in")
        monkeypatch.setenv("INITIAL_ADMIN_PASSWORD", "StrongAdminPass#2026")
        get_settings.cache_clear()

        seed_database(db)
        admins = db.query(User).filter(User.role == "admin").all()
        assert len(admins) == 1
        assert admins[0].username == "pu_admin"
        assert db.query(User).filter(User.username == "student").first() is None
    finally:
        db.close()
        eng.dispose()
        get_settings.cache_clear()


def test_insecure_reset_password_endpoint_removed(client):
    r = client.post("/api/auth/reset-password", json={"identifier": "admin", "new_password": "HackedPassword123"})
    assert r.status_code in (404, 405)


def test_request_reset_fails_safely_when_smtp_unconfigured(client, monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)
    monkeypatch.delenv("SMTP_FROM_EMAIL", raising=False)
    monkeypatch.delenv("SMTP_USERNAME", raising=False)
    get_settings.cache_clear()

    # Same 503 response regardless of whether account exists (no enumeration)
    r_valid = client.post("/api/auth/request-reset", json={"identifier": "student"})
    r_unknown = client.post("/api/auth/request-reset", json={"identifier": "nonexistent_person_xyz"})
    assert r_valid.status_code == 503
    assert r_unknown.status_code == 503
    assert r_valid.json()["detail"] == r_unknown.json()["detail"]

    db = SessionLocal()
    try:
        assert db.query(PasswordResetToken).count() == 0
    finally:
        db.close()
        get_settings.cache_clear()


def test_secure_smtp_reset_token_lifecycle_and_no_log_leak(client, monkeypatch, caplog):
    # Create an isolated test user so seeded user credentials stay untouched
    db = SessionLocal()
    try:
        test_user = User(
            username="reset_tester",
            email="reset_tester@presidencyuniversity.in",
            full_name="Reset Tester",
            role="student",
            password_hash=hash_password("InitialPass1"),
            department="CSE",
            reg_no="2026CSE999",
            is_active=True,
        )
        db.add(test_user)
        db.commit()
        db.refresh(test_user)
        test_uid = test_user.id
    finally:
        db.close()

    sent_emails = []

    class DummySMTP:
        def __init__(self, host, port, timeout=10):
            self.host = host
            self.port = port

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def ehlo(self):
            pass

        def starttls(self, context=None):
            pass

        def login(self, user, pwd):
            pass

        def send_message(self, msg):
            sent_emails.append({"to": msg["To"], "body": msg.get_content()})

    monkeypatch.setenv("SMTP_HOST", "smtp.example.org")
    monkeypatch.setenv("SMTP_PORT", "587")
    monkeypatch.setenv("SMTP_USERNAME", "noreply@presidencyuniversity.in")
    monkeypatch.setenv("SMTP_PASSWORD", "app-password-placeholder")
    monkeypatch.setenv("SMTP_FROM_EMAIL", "noreply@presidencyuniversity.in")
    monkeypatch.setattr("app.services.email_service.smtplib.SMTP", DummySMTP)
    get_settings.cache_clear()

    with caplog.at_level(logging.INFO):
        # Non-enumerating 200 on both unknown and valid accounts
        r_missing = client.post("/api/auth/request-reset", json={"identifier": "unknown_user_404"})
        r_found = client.post("/api/auth/request-reset", json={"identifier": "reset_tester"})

    assert r_missing.status_code == 200
    assert r_found.status_code == 200
    assert r_missing.json()["message"] == r_found.json()["message"]
    assert len(sent_emails) == 1
    assert sent_emails[0]["to"] == "reset_tester@presidencyuniversity.in"

    # Extract raw token sent via email
    m = re.search(r"token=([A-Za-z0-9_-]{20,})", sent_emails[0]["body"])
    assert m, "Reset link did not include verification token"
    raw_token = m.group(1)

    # Confirm logs NEVER contain the raw reset token or SMTP password
    assert raw_token not in caplog.text
    assert "app-password-placeholder" not in caplog.text

    # Database must store ONLY the SHA-256 hash, never raw token
    expected_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    db = SessionLocal()
    try:
        rows = db.query(PasswordResetToken).filter(PasswordResetToken.user_id == test_uid).all()
        assert len(rows) == 1
        assert rows[0].token_hash == expected_hash
        assert rows[0].token_hash != raw_token
        assert rows[0].used_at is None
    finally:
        db.close()

    # Confirm new password works via token and single-use blocks replay
    r_confirm = client.post(
        "/api/auth/confirm-reset",
        json={"token": raw_token, "new_password": "UpdatedPass2026"},
    )
    assert r_confirm.status_code == 200

    # Replay must fail cleanly
    r_replay = client.post(
        "/api/auth/confirm-reset",
        json={"token": raw_token, "new_password": "AnotherPass2026"},
    )
    assert r_replay.status_code == 400

    # Old password fails, new password succeeds
    assert _login(client, "reset_tester", "InitialPass1").status_code == 401
    assert _login(client, "reset_tester", "UpdatedPass2026").status_code == 200

    # Expired token test
    expired_raw = "ExpiredTokenTest_" + "A" * 24
    db = SessionLocal()
    try:
        db.add(
            PasswordResetToken(
                user_id=test_uid,
                token_hash=hashlib.sha256(expired_raw.encode("utf-8")).hexdigest(),
                expires_at=datetime.now(timezone.utc) - timedelta(minutes=2),
            )
        )
        db.commit()
    finally:
        db.close()

    r_exp = client.post(
        "/api/auth/confirm-reset",
        json={"token": expired_raw, "new_password": "ShouldNotWork1"},
    )
    assert r_exp.status_code == 400
    get_settings.cache_clear()


def test_rate_limiting_and_rbac_hardening(client):
    # Profile update forbids undocumented privilege-escalation fields
    stu = _login(client, "student", "Student@123", "student")
    assert stu.status_code == 200
    stu_hdr = {"Authorization": f"Bearer {stu.json()['access_token']}"}
    escalate = client.put("/api/auth/me", headers=stu_hdr, json={"full_name": "Evil", "role": "admin"})
    assert escalate.status_code == 422

    # Admin cannot self-disable or self-demote
    adm = _login(client, "admin", "Admin@123", "admin")
    assert adm.status_code == 200
    adm_data = adm.json()
    adm_hdr = {"Authorization": f"Bearer {adm_data['access_token']}"}
    adm_id = adm_data["user"]["id"]
    assert client.put(f"/api/admin/users/{adm_id}", headers=adm_hdr, json={"is_active": False}).status_code == 400
    assert client.put(f"/api/admin/users/{adm_id}", headers=adm_hdr, json={"role": "student"}).status_code == 400

    # Rate limiting triggers HTTP 429 on brute-force attempts
    hit_429 = False
    for i in range(15):
        resp = _login(client, "student", f"WrongPassword{i}")
        if resp.status_code == 429:
            hit_429 = True
            assert "retry-after" in {k.lower(): v for k, v in resp.headers.items()}
            break
    assert hit_429 is True


def test_security_headers_and_api_404_guard(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["database"] == "ok"
    headers = {k.lower(): v for k, v in r.headers.items()}
    assert headers.get("x-content-type-options") == "nosniff"
    assert headers.get("x-frame-options") == "SAMEORIGIN"
    assert headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert headers.get("cache-control") == "no-store"

    # When built SPA exists, verify SPA HTML disables stale heuristic caching, HEAD / succeeds, and legacy3d revalidates
    root_res = client.get("/")
    if root_res.status_code == 200 and "text/html" in root_res.headers.get("content-type", ""):
        rh = {k.lower(): v for k, v in root_res.headers.items()}
        assert "no-store" in rh.get("cache-control", "")
        assert "no-cache" in rh.get("cache-control", "")
        assert rh.get("pragma") == "no-cache"
        assert client.head("/").status_code == 200
        assert "scene3d.js?v=" in root_res.text

        l3d = client.get("/legacy3d/scene3d.js?v=20261228r2")
        assert l3d.status_code == 200
        assert l3d.headers.get("cache-control") == "no-cache, must-revalidate"
        assert "_buildMapBorder" in l3d.text

    missing_api = client.get("/api/nonexistent-endpoint")
    assert missing_api.status_code == 404
    assert missing_api.json()["detail"] == "API endpoint not found"


def test_existing_sqlite_backup_upgrades_cleanly(tmp_path):
    src_db = BACKEND_DIR / "campus_connect.db"
    if not src_db.exists():
        pytest.skip("Local campus_connect.db not present")
    cloned = tmp_path / "cloned_upgrade_check.db"
    shutil.copy2(src_db, cloned)
    eng = create_engine(f"sqlite:///{cloned.as_posix()}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=eng)
    LocalSession = sessionmaker(bind=eng, autoflush=False, autocommit=False)
    db = LocalSession()
    try:
        assert db.query(User).count() >= 3
        assert db.query(PasswordResetToken).count() == 0
    finally:
        db.close()
        eng.dispose()
