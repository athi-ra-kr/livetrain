"""
WhatsApp notifications via MSG91.

Sends login credentials, password resets, and session reminders over
WhatsApp using MSG91's WhatsApp API. Controlled by two settings (see
config/settings.py / .env.example):

    NOTIFICATIONS_ENABLED  — master on/off switch
    MSG91_AUTH_KEY         — your MSG91 account's auth key
    MSG91_WHATSAPP_NUMBER  — your MSG91-registered WhatsApp sender number

When NOTIFICATIONS_ENABLED is False (the default), every call here just
logs what *would* have been sent — useful for local development without
burning real MSG91 credits or needing a configured account.

MSG91 WhatsApp messages are template-based: you must first create and
get approval for message templates in the MSG91 dashboard
(https://control.msg91.com/), then reference them by name here. The
template names below (login_credentials, password_reset,
session_reminder) are placeholders — replace them with whatever you
name your actual approved templates, and adjust the `variables` dict
keys to match each template's defined placeholder fields.
"""

import logging

import requests
from django.conf import settings

logger = logging.getLogger('accounts.notifications')

MSG91_WHATSAPP_API_URL = "https://control.msg91.com/api/v5/whatsapp/whatsapp-outbound-message/"
REQUEST_TIMEOUT_SECONDS = 10


def _send_whatsapp(phone_number, template_name, variables):
    if not phone_number:
        logger.info("Skipped WhatsApp notification (%s): user has no phone number on file.", template_name)
        return False

    if not settings.NOTIFICATIONS_ENABLED:
        logger.info(
            "[DISABLED] Would send WhatsApp '%s' to %s with %s. "
            "Set NOTIFICATIONS_ENABLED=True and configure MSG91_* settings to send for real.",
            template_name, phone_number, variables,
        )
        return False

    if not settings.MSG91_AUTH_KEY or not settings.MSG91_WHATSAPP_NUMBER:
        logger.error(
            "NOTIFICATIONS_ENABLED is True but MSG91_AUTH_KEY / MSG91_WHATSAPP_NUMBER "
            "aren't configured. Cannot send '%s' to %s.", template_name, phone_number,
        )
        return False

    payload = {
        "integrated_number": settings.MSG91_WHATSAPP_NUMBER,
        "content_type": "template",
        "payload": {
            "messaging_product": "whatsapp",
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": "en", "policy": "deterministic"},
                "to_and_components": [
                    {
                        "to": [phone_number],
                        "components": {
                            "body_1": {"type": "text", "value": str(v)}
                            for v in variables.values()
                        },
                    }
                ],
            },
        },
    }

    try:
        response = requests.post(
            MSG91_WHATSAPP_API_URL,
            headers={"authkey": settings.MSG91_AUTH_KEY, "Content-Type": "application/json"},
            json=payload,
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        if response.status_code >= 400:
            logger.error(
                "MSG91 WhatsApp send failed (%s) for %s: HTTP %s — %s",
                template_name, phone_number, response.status_code, response.text[:500],
            )
            return False
        logger.info("WhatsApp '%s' sent to %s.", template_name, phone_number)
        return True
    except requests.RequestException as exc:
        logger.error("MSG91 WhatsApp request error (%s) for %s: %s", template_name, phone_number, exc)
        return False


def send_login_credentials(user, raw_password):
    return _send_whatsapp(
        user.phone_number,
        template_name='login_credentials',
        variables={'username': user.username, 'password': raw_password},
    )


def send_session_reminder(user, live_session):
    return _send_whatsapp(
        user.phone_number,
        template_name='session_reminder',
        variables={
            'session_title': live_session.title,
            'scheduled_at': live_session.scheduled_at.strftime('%d %b %Y, %I:%M %p'),
        },
    )


def send_password_reset_notification(user, raw_password):
    return _send_whatsapp(
        user.phone_number,
        template_name='password_reset',
        variables={'username': user.username, 'password': raw_password},
    )
