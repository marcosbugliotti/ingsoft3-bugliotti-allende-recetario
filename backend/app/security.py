import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)


def create_access_token(subject: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.access_token_expire_minutes
    )
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


def new_opaque_token() -> str:
    """Para refresh tokens y tokens de reset: un valor random, no un JWT.

    Se puede revocar buscándolo en la base (un JWT válido no se puede invalidar
    antes de su propio vencimiento sin una lista de bloqueo aparte)."""
    return secrets.token_urlsafe(48)


def hash_token(raw_token: str) -> str:
    """Lo único que se guarda en la base. Un volcado de la base no expone
    tokens usables: hace falta el valor crudo, que solo tuvo el cliente."""
    return hashlib.sha256(raw_token.encode()).hexdigest()
