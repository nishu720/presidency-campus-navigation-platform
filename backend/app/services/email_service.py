"""Provider-independent SMTP delivery service for time-limited password reset tokens."""

from email.message import EmailMessage
from email.utils import formataddr
import logging
import smtplib
import ssl

from ..config import Settings

logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    """Raised when SMTP transport is unconfigured or fails without exposing sensitive details."""


def is_smtp_configured(settings: Settings) -> bool:
    """Return True only when explicit SMTP host, port, and sender/auth fields are provided."""
    host = (settings.SMTP_HOST or "").strip()
    sender = (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME or "").strip()
    if not host or settings.SMTP_PORT <= 0 or not sender:
        return False
    # If SMTP_USERNAME is set, a matching password is required
    if (settings.SMTP_USERNAME or "").strip() and not (settings.SMTP_PASSWORD or ""):
        return False
    return True


def send_password_reset_email(
    settings: Settings,
    *,
    to_email: str,
    full_name: str,
    reset_token: str,
    reset_link: str,
    expires_minutes: int,
) -> None:
    """Send password reset instructions via standard SMTP. Never logs tokens or credentials."""
    if not is_smtp_configured(settings):
        raise EmailDeliveryError("SMTP email service is not configured.")

    sender_email = (settings.SMTP_FROM_EMAIL or settings.SMTP_USERNAME).strip()
    sender_name = (settings.SMTP_FROM_NAME or settings.APP_NAME).strip()

    msg = EmailMessage()
    msg["Subject"] = f"{settings.APP_NAME} — Password Reset Request"
    msg["From"] = formataddr((sender_name, sender_email))
    msg["To"] = to_email

    greeting_name = (full_name or "Campus Member").strip()
    lines = [
        f"Hello {greeting_name},",
        "",
        f"A password reset was requested for your {settings.APP_NAME} account.",
        f"This reset verification token is single-use and expires in {expires_minutes} minutes.",
        "",
    ]
    if reset_link:
        lines.extend([
            "Open this link to set a new password:",
            reset_link,
            "",
        ])
    lines.extend([
        "Or paste this verification token into the Confirm Password Reset form:",
        reset_token,
        "",
        "If you did not request this reset, you can safely ignore this email — your password will remain unchanged.",
    ])
    msg.set_content("\n".join(lines))

    timeout = max(3, min(30, int(settings.SMTP_TIMEOUT_SEC or 10)))
    tls_context = ssl.create_default_context()

    try:
        if settings.SMTP_USE_SSL:
            with smtplib.SMTP_SSL(
                settings.SMTP_HOST.strip(),
                int(settings.SMTP_PORT),
                timeout=timeout,
                context=tls_context,
            ) as server:
                if settings.SMTP_USERNAME.strip():
                    server.login(settings.SMTP_USERNAME.strip(), settings.SMTP_PASSWORD)
                server.send_message(msg)
        else:
            with smtplib.SMTP(
                settings.SMTP_HOST.strip(),
                int(settings.SMTP_PORT),
                timeout=timeout,
            ) as server:
                server.ehlo()
                if settings.SMTP_USE_TLS:
                    server.starttls(context=tls_context)
                    server.ehlo()
                if settings.SMTP_USERNAME.strip():
                    server.login(settings.SMTP_USERNAME.strip(), settings.SMTP_PASSWORD)
                server.send_message(msg)
    except Exception as exc:
        # Log class name only — NEVER log reset_token, recipient address PII, or SMTP credentials.
        logger.warning("SMTP password reset delivery failed (%s).", type(exc).__name__)
        raise EmailDeliveryError("Unable to deliver password reset email right now.") from exc
