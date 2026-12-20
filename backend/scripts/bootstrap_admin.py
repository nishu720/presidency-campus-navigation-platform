"""One-time secure CLI bootstrap for the initial production administrator account.

Safety guarantees:
- Connects directly to the configured PostgreSQL (or isolated target) database.
- Accepts database URL and admin credentials via hidden interactive input or temporary env vars.
- Uses app.auth.hash_password (PBKDF2-HMAC-SHA256, 200,000 iterations, random 16-byte salt).
- Assigns strictly role='admin' and refuses to create duplicate or additional admins.
- Never stores, logs, or echoes plaintext passwords or connection strings.
- Never restores excluded development demo accounts or demo favorites.
"""

import argparse
import getpass
import json
import os
from pathlib import Path
import re
import sys
from typing import Optional

from sqlalchemy import inspect, or_
from sqlalchemy.orm import sessionmaker

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.auth import hash_password  # noqa: E402
from app.database import Base, create_engine_for_url, normalize_database_url  # noqa: E402
from app.models import FavoriteLocation, User  # noqa: E402

_USERNAME_RX = re.compile(r"^[a-z0-9][a-z0-9_.-]{2,63}$")
_EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_FORBIDDEN_PASSWORDS = {"Admin@123", "Student@123", "Faculty@123", "password", "admin123"}


class BootstrapError(ValueError):
    """Raised on validation failure or existing-admin duplicate guard without leaking secrets."""


def validate_admin_inputs(username: str, email: str, full_name: str, password: str) -> tuple[str, str, str]:
    uname = (username or "").strip().lower()
    if not _USERNAME_RX.match(uname):
        raise BootstrapError(
            "Invalid admin username: use 3-64 lowercase letters, digits, '.', '_' or '-'."
        )
    if uname in {"student", "faculty"}:
        raise BootstrapError("Reserved demo username cannot be used for the production administrator.")

    norm_email = (email or "").strip().lower()
    if len(norm_email) > 160 or not _EMAIL_RX.match(norm_email):
        raise BootstrapError("Invalid administrator email address.")

    clean_name = (full_name or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 120:
        raise BootstrapError("Administrator full name must be 2-120 characters.")

    pwd = password or ""
    if (
        len(pwd.strip()) < 12
        or len(pwd) > 128
        or pwd in _FORBIDDEN_PASSWORDS
        or not any(c.isupper() for c in pwd)
        or not any(c.islower() for c in pwd)
        or not any(c.isdigit() for c in pwd)
    ):
        raise BootstrapError(
            "Administrator password must be 12-128 characters, distinct from dev defaults, "
            "and contain uppercase, lowercase, and numeric characters."
        )

    return uname, norm_email, clean_name


def create_initial_admin(
    target_url: str,
    *,
    username: str,
    email: str,
    full_name: str,
    password: str,
    department: str = "Campus Infrastructure & IT",
    reg_no: str = "ADM-PU-001",
) -> dict:
    uname, norm_email, clean_name = validate_admin_inputs(username, email, full_name, password)
    norm_url = normalize_database_url(target_url)
    engine = create_engine_for_url(norm_url)

    try:
        if not inspect(engine).has_table("users"):
            raise BootstrapError("Target database is missing 'users' table. Run 'alembic upgrade head' first.")

        Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        db = Session()
        try:
            existing_admins = db.query(User).filter(User.role == "admin").count()
            if existing_admins > 0:
                raise BootstrapError(
                    f"Refusing bootstrap: {existing_admins} administrator account(s) already exist. "
                    "Use Admin Control Centre to manage additional accounts."
                )

            dup = db.query(User).filter(or_(User.username == uname, User.email == norm_email)).first()
            if dup is not None:
                raise BootstrapError("Refusing bootstrap: username or email is already registered.")

            admin_user = User(
                username=uname,
                email=norm_email,
                full_name=clean_name,
                role="admin",
                password_hash=hash_password(password),
                department=(department or "").strip()[:120],
                reg_no=(reg_no or "").strip()[:64],
                is_active=True,
            )
            db.add(admin_user)
            db.commit()
            db.refresh(admin_user)

            return {
                "created": True,
                "user_id": admin_user.id,
                "username": admin_user.username,
                "role": admin_user.role,
                "is_active": admin_user.is_active,
                "total_users": db.query(User).count(),
                "favorite_locations_count": db.query(FavoriteLocation).count(),
            }
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
    finally:
        engine.dispose()


def main() -> int:
    parser = argparse.ArgumentParser(description="Create one initial production admin directly in PostgreSQL.")
    parser.add_argument("--target", default="", help="Optional target DATABASE_URL (prefer DATABASE_URL env or hidden prompt)")
    parser.add_argument("--username", default=os.environ.get("INITIAL_ADMIN_USERNAME", ""))
    parser.add_argument("--email", default=os.environ.get("INITIAL_ADMIN_EMAIL", ""))
    parser.add_argument("--full-name", default=os.environ.get("INITIAL_ADMIN_FULL_NAME", "Campus Operations Admin"))
    parser.add_argument("--department", default="Campus Infrastructure & IT")
    parser.add_argument("--reg-no", default="ADM-PU-001")
    args = parser.parse_args()

    target_url = (args.target or os.environ.get("DATABASE_URL") or "").strip()
    if not target_url:
        target_url = getpass.getpass("PostgreSQL DATABASE_URL (input hidden): ").strip()
    if not target_url:
        print("ERROR: Target DATABASE_URL is required.", file=sys.stderr)
        return 2

    username = args.username.strip() or input("Initial admin username (e.g. campus_admin): ").strip()
    email = args.email.strip() or input("Initial admin university email: ").strip()
    full_name = args.full_name.strip() or input("Initial admin full name [Campus Operations Admin]: ").strip() or "Campus Operations Admin"

    password = os.environ.get("INITIAL_ADMIN_PASSWORD", "")
    if not password:
        p1 = getpass.getpass("Initial admin password (>=12 chars, upper+lower+digit, hidden): ")
        p2 = getpass.getpass("Confirm initial admin password (hidden): ")
        if p1 != p2:
            print("ERROR: Passwords do not match.", file=sys.stderr)
            return 2
        password = p1

    try:
        result = create_initial_admin(
            target_url,
            username=username,
            email=email,
            full_name=full_name,
            password=password,
            department=args.department,
            reg_no=args.reg_no,
        )
        print(json.dumps(result, indent=2))
        return 0
    except BootstrapError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
