"""E-mail delivery. In ``console`` mode nothing is sent: the message is logged and the caller
reports ``email_sent=False`` so the UI never pretends an e-mail went out."""
import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

log = logging.getLogger("app.email")


def send_email(to: str, subject: str, body: str) -> bool:
    """Return True only if an e-mail was actually handed to an SMTP server."""
    s = get_settings()
    if s.EMAIL_MODE != "smtp":
        log.warning("[DEV EMAIL - NOT SENT] to=%s subject=%s\n%s", to, subject, body)
        return False
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.SMTP_FROM or s.SMTP_USERNAME, to, subject
    msg.set_content(body)
    try:
        with smtplib.SMTP(s.SMTP_HOST, s.SMTP_PORT, timeout=15) as smtp:
            if s.SMTP_USE_TLS:
                smtp.starttls()
            if s.SMTP_USERNAME:
                smtp.login(s.SMTP_USERNAME, s.SMTP_PASSWORD)
            smtp.send_message(msg)
        return True
    except Exception:  # pragma: no cover - network dependent
        log.exception("SMTP delivery failed")
        return False
