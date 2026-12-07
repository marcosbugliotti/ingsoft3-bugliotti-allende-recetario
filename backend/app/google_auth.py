from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from app.config import settings


class GoogleTokenError(Exception):
    pass


def verify_google_id_token(raw_id_token: str) -> dict:
    """Valida la firma y el `aud` (nuestro client id) contra los servidores de
    Google. Lanza GoogleTokenError si algo no cierra; nunca confía en lo que
    venga del lado del cliente sin esta verificación."""
    if not settings.google_client_id:
        raise GoogleTokenError("Login con Google no está configurado")
    try:
        payload = id_token.verify_oauth2_token(
            raw_id_token, google_requests.Request(), settings.google_client_id
        )
    except ValueError as exc:
        raise GoogleTokenError(str(exc)) from exc

    if not payload.get("email_verified"):
        raise GoogleTokenError("El email de Google no está verificado")

    return payload
