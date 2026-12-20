from datetime import datetime, timedelta, timezone
import hashlib
import logging
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..auth import create_access_token, get_current_user, hash_password, verify_password
from ..config import get_settings
from ..database import get_db
from ..models import PasswordResetToken, User
from ..rate_limit import (
    extract_client_ip,
    login_fail_ident_limiter,
    login_ip_limiter,
    register_ip_limiter,
    reset_confirm_ip_limiter,
    reset_req_ident_limiter,
    reset_req_ip_limiter,
)
from ..schemas import (
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequestCreate,
    RegisterRequest,
    UserProfileUpdate,
)
from ..services.email_service import (
    EmailDeliveryError,
    is_smtp_configured,
    send_password_reset_email,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["Authentication"])

_NON_ENUMERATING_RESET_MSG = (
    "If an active account matches that username or email, password reset instructions have been sent."
)


def _as_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def _user_dict(u: User) -> dict:
    return {
        "id": u.id,
        "username": u.username,
        "email": u.email,
        "full_name": u.full_name,
        "role": u.role,
        "department": u.department,
        "reg_no": u.reg_no,
        "is_active": u.is_active,
        "created_at": u.created_at.isoformat() if u.created_at else None,
    }


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = extract_client_ip(request)
    ident = payload.identifier.strip().lower()
    login_ip_limiter.check(ip)
    login_fail_ident_limiter.ensure_allowed(f"acct:{ident}")

    user = (
        db.query(User)
        .filter(or_(User.username.ilike(ident), User.email.ilike(ident)))
        .first()
    )
    if not user or not verify_password(payload.password, user.password_hash):
        login_fail_ident_limiter.record(f"acct:{ident}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    login_fail_ident_limiter.reset_key(f"acct:{ident}")

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been disabled by an administrator.",
        )
    if payload.expected_role and user.role != payload.expected_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This account belongs to role '{user.role}', not '{payload.expected_role}'. Switch to the {user.role.title()} login tab.",
        )
    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    register_ip_limiter.check(extract_client_ip(request))

    # Self-registration is restricted strictly to student or faculty; admin accounts require admin privilege
    role = payload.role.lower().strip()
    if role not in ("student", "faculty"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Self-registration is permitted only for Student or Faculty accounts.",
        )
    uname = payload.username.strip().lower()
    email = payload.email.strip().lower()
    if db.query(User).filter(or_(User.username == uname, User.email == email)).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email is already registered.")

    user = User(
        username=uname,
        email=email,
        full_name=payload.full_name.strip(),
        role=role,
        password_hash=hash_password(payload.password),
        department=payload.department.strip(),
        reg_no=payload.reg_no.strip(),
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


@router.post("/request-reset")
def request_password_reset(
    payload: PasswordResetRequestCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    ip = extract_client_ip(request)
    ident = payload.identifier.strip().lower()
    reset_req_ip_limiter.check(ip)
    reset_req_ident_limiter.check(f"reset:{ident}")

    settings = get_settings()
    if not is_smtp_configured(settings):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Password reset email service is not configured. Please contact the campus administrator.",
        )

    user = (
        db.query(User)
        .filter(or_(User.username.ilike(ident), User.email.ilike(ident)))
        .first()
    )
    if not user or not user.is_active:
        return {"message": _NON_ENUMERATING_RESET_MSG}

    now = datetime.now(timezone.utc)
    # Invalidate previously issued unused tokens for this user
    (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .update({"used_at": now}, synchronize_session=False)
    )

    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = now + timedelta(minutes=int(settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES))
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
    )
    db.flush()

    base_url = (
        settings.PASSWORD_RESET_URL_BASE
        or settings.RENDER_EXTERNAL_URL
        or str(request.base_url)
    ).strip().rstrip("/")
    reset_link = f"{base_url}/login?mode=confirm-reset&token={raw_token}" if base_url else ""

    try:
        send_password_reset_email(
            settings,
            to_email=user.email,
            full_name=user.full_name,
            reset_token=raw_token,
            reset_link=reset_link,
            expires_minutes=int(settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES),
        )
        db.commit()
    except EmailDeliveryError:
        db.rollback()
        logger.warning("Password reset request aborted during SMTP delivery.")

    return {"message": _NON_ENUMERATING_RESET_MSG}


@router.post("/confirm-reset")
def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    reset_confirm_ip_limiter.check(extract_client_ip(request))

    raw_token = payload.token.strip()
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    reset_row = (
        db.query(PasswordResetToken)
        .filter(PasswordResetToken.token_hash == token_hash)
        .first()
    )
    if not reset_row or reset_row.used_at is not None or _as_utc(reset_row.expires_at) <= now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    # Atomic single-use claim prevents race-condition token replay
    claimed = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.id == reset_row.id,
            PasswordResetToken.used_at.is_(None),
        )
        .update({"used_at": now}, synchronize_session=False)
    )
    if claimed != 1:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user = db.query(User).filter(User.id == reset_row.user_id).first()
    if not user or not user.is_active:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token.",
        )

    user.password_hash = hash_password(payload.new_password)
    (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
        )
        .update({"used_at": now}, synchronize_session=False)
    )
    db.commit()
    return {"message": "Password reset successful. Please sign in with your new password."}


@router.get("/me")
def get_me(user: User = Depends(get_current_user)):
    return {"user": _user_dict(user)}


@router.put("/me")
def update_me(payload: UserProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.full_name is not None and payload.full_name.strip():
        user.full_name = payload.full_name.strip()
    if payload.department is not None:
        user.department = payload.department.strip()
    if payload.reg_no is not None:
        user.reg_no = payload.reg_no.strip()
    db.commit()
    db.refresh(user)
    return {"user": _user_dict(user)}


@router.post("/logout")
def logout():
    return {"message": "Logged out successfully."}
