import logging

import httpx

from app.config import settings

logger = logging.getLogger("recetario.email")

RESEND_URL = "https://api.resend.com/emails"


def send_password_reset_email(to_email: str, reset_link: str) -> None:
    """Sin API key configurada, no manda nada y solo loguea: así local/tests
    no necesitan una cuenta de Resend para correr."""
    if not settings.resend_api_key:
        # En producción RESEND_API_KEY siempre va a estar seteada, así que esta
        # rama nunca corre ahí. Loguear el link es lo que permite probar el
        # flujo completo en local/QA sin necesitar una cuenta de Resend.
        logger.info("RESEND_API_KEY no configurada; no se envía email. Link para %s: %s", to_email, reset_link)
        return

    html = (
        f"<p>Pediste restablecer tu contraseña en Recetario.</p>"
        f'<p><a href="{reset_link}">Hacé clic acá para elegir una nueva</a>.</p>'
        f"<p>Si no fuiste vos, ignorá este mail.</p>"
    )
    response = httpx.post(
        RESEND_URL,
        headers={"Authorization": f"Bearer {settings.resend_api_key}"},
        json={
            "from": settings.email_from,
            "to": [to_email],
            "subject": "Restablecer tu contraseña",
            "html": html,
        },
        timeout=10,
    )
    response.raise_for_status()
