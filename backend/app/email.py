import logging

import httpx

from app.config import settings

logger = logging.getLogger("recetario.email")

RESEND_URL = "https://api.resend.com/emails"


def _send(to_email: str, subject: str, html: str, link_for_log: str) -> None:
    """Sin API key configurada, no manda nada y solo loguea el link: así
    local/tests no necesitan una cuenta de Resend para correr, y en
    producción (donde la key siempre va a estar puesta) esta rama no corre."""
    if not settings.resend_api_key:
        logger.info(
            "RESEND_API_KEY no configurada; no se envía email a %s. Link: %s",
            to_email,
            link_for_log,
        )
        return

    response = httpx.post(
        RESEND_URL,
        headers={"Authorization": f"Bearer {settings.resend_api_key}"},
        json={"from": settings.email_from, "to": [to_email], "subject": subject, "html": html},
        timeout=10,
    )
    response.raise_for_status()


def send_password_reset_email(to_email: str, reset_link: str) -> None:
    html = (
        f"<p>Pediste restablecer tu contraseña en Recetario.</p>"
        f'<p><a href="{reset_link}">Hacé clic acá para elegir una nueva</a>.</p>'
        f"<p>Si no fuiste vos, ignorá este mail.</p>"
    )
    _send(to_email, "Restablecer tu contraseña", html, reset_link)


def send_verification_email(to_email: str, verify_link: str) -> None:
    html = (
        f"<p>Confirmá tu email en Recetario para terminar de crear tu cuenta.</p>"
        f'<p><a href="{verify_link}">Hacé clic acá para confirmarlo</a>.</p>'
        f"<p>Si no fuiste vos, ignorá este mail.</p>"
    )
    _send(to_email, "Confirmá tu email", html, verify_link)
