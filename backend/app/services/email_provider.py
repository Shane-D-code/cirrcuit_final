"""Email provider abstraction (Module C — Notification Infrastructure).

Defines a pluggable ``EmailProvider`` interface. Core business transactions
never depend on successful email delivery: notifications are persisted first
and delivered asynchronously by a background worker.

Implementations:
- ``StubEmailProvider``: logs the message (development / tests).
- ``SmtpEmailProvider``: real SMTP delivery (production).

Never raise from a caller's transaction; delivery failures are recorded on the
notification delivery row and retried.
"""

from __future__ import annotations

import logging
import smtplib
from email.mime.text import MIMEText
from email.utils import formataddr
from typing import Protocol

from app.core.config import get_settings

logger = logging.getLogger("circuit.notifications.email")


class EmailMessage:
    """A single outbound email."""

    def __init__(
        self,
        *,
        to: str,
        subject: str,
        body: str,
        html: str | None = None,
        reply_to: str | None = None,
    ) -> None:
        self.to = to
        self.subject = subject
        self.body = body
        self.html = html
        self.reply_to = reply_to


class EmailProvider(Protocol):
    """Send an email. Returns a message id on success, raises on failure."""

    def send(self, message: EmailMessage) -> str:  # pragma: no cover - interface
        ...


class StubEmailProvider:
    """Logs emails instead of sending. Safe for local development and CI."""

    def send(self, message: EmailMessage) -> str:
        logger.info(
            "email_stub_send",
            extra={
                "event": "email_stub_send",
                "to": message.to,
                "subject": message.subject,
                "has_html": message.html is not None,
            },
        )
        return "stub-" + message.to


class SmtpEmailProvider:
    """Real SMTP delivery."""

    def __init__(
        self,
        host: str,
        port: int,
        username: str | None,
        password: str | None,
        from_email: str,
        use_tls: bool = True,
        timeout: int = 30,
    ) -> None:
        self._host = host
        self._port = port
        self._username = username
        self._password = password
        self._from_email = from_email
        self._use_tls = use_tls
        self._timeout = timeout

    def send(self, message: EmailMessage) -> str:
        msg = MIMEText(
            message.html or message.body, "html" if message.html else "plain", "utf-8"
        )
        msg["Subject"] = message.subject
        msg["From"] = formataddr(("CIRCUIT", self._from_email))
        msg["To"] = message.to
        if message.reply_to:
            msg["Reply-To"] = message.reply_to

        with smtplib.SMTP(self._host, self._port, timeout=self._timeout) as smtp:
            if self._use_tls:
                smtp.starttls()
            if self._username and self._password:
                smtp.login(self._username, self._password)
            smtp.sendmail(self._from_email, [message.to], msg.as_string())
        return f"smtp-{message.to}"


def get_email_provider() -> EmailProvider:
    """Build the provider configured by NOTIFICATION_EMAIL_PROVIDER.

    SMTP credentials must come from environment variables (never .env in
    production — use a secret manager).
    """
    settings = get_settings()
    provider = settings.notification_email_provider
    if provider == "stub":
        return StubEmailProvider()
    if provider == "smtp":
        import os

        return SmtpEmailProvider(
            host=settings.notification_smtp_host or "localhost",
            port=settings.notification_smtp_port,
            username=settings.notification_smtp_username,
            password=os.environ.get("SMTP_PASSWORD"),
            from_email=settings.notification_from_email,
        )
    # provider == "ses" or unknown: fall back to stub so email never blocks
    # core transactions; log a warning in production.
    if settings.app_env == "production":
        logger.warning(
            "email_provider_unconfigured",
            extra={"event": "email_provider_unconfigured", "provider": provider},
        )
    return StubEmailProvider()
