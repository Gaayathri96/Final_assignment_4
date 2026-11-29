"""Booking confirmations: email (Resend API or SMTP) + WhatsApp click-to-chat links.

Nothing here is required: without RESEND_API_KEY / SMTP_HOST the confirmation is only logged.
"""
import logging
import smtplib
from email.message import EmailMessage
from urllib.parse import quote

import httpx

from app.config import settings

logger = logging.getLogger("slotease.notifications")


def whatsapp_link(phone_digits: str, text: str) -> str:
    return f"https://wa.me/{phone_digits}?text={quote(text)}"


def send_email(to: str, subject: str, body: str) -> None:
    try:
        if settings.RESEND_API_KEY:
            r = httpx.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"},
                json={"from": settings.EMAIL_FROM, "to": [to], "subject": subject, "text": body},
                timeout=10,
            )
            r.raise_for_status()
            logger.info("Email sent via Resend to %s", to)
        elif settings.SMTP_HOST:
            msg = EmailMessage()
            msg["From"] = settings.EMAIL_FROM
            msg["To"] = to
            msg["Subject"] = subject
            msg.set_content(body)
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as s:
                s.starttls()
                if settings.SMTP_USER:
                    s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                s.send_message(msg)
            logger.info("Email sent via SMTP to %s", to)
        else:
            logger.info("[email disabled] to=%s subject=%s\n%s", to, subject, body)
    except Exception:  # never let a notification failure break a booking
        logger.exception("Could not send email to %s", to)
