from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.email import send_password_reset_email
from app.google_auth import GoogleTokenError, verify_google_id_token
from app.models import PasswordResetToken, RefreshToken, User
from app.schemas import (
    ForgotPasswordRequest,
    GoogleLoginRequest,
    RefreshRequest,
    ResetPasswordRequest,
    Token,
    UserCreate,
    UserLogin,
    UserOut,
)
from app.security import (
    create_access_token,
    hash_password,
    hash_token,
    new_opaque_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _issue_token_pair(db: Session, user: User) -> Token:
    raw_refresh = new_opaque_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.refresh_token_expire_days),
        )
    )
    db.commit()
    return Token(access_token=create_access_token(str(user.id)), refresh_token=raw_refresh)


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="El email ya está registrado"
        )
    user = User(email=data.email, name=data.name, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if (
        user is None
        or user.password_hash is None  # cuenta creada por Google, sin contraseña propia
        or not verify_password(data.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Credenciales inválidas"
        )
    return _issue_token_pair(db, user)


@router.post("/refresh", response_model=Token)
def refresh(data: RefreshRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(data.refresh_token)
    stored = db.query(RefreshToken).filter(RefreshToken.token_hash == token_hash).first()

    if stored is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")

    if stored.revoked_at is not None:
        # Reuso de un refresh token ya rotado: probable robo. Se cierra toda la
        # sesión de ese usuario, no solo este token, hasta que vuelva a loguearse.
        db.query(RefreshToken).filter(
            RefreshToken.user_id == stored.user_id, RefreshToken.revoked_at.is_(None)
        ).update({"revoked_at": datetime.now(timezone.utc)})
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido")

    if stored.expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token vencido")

    stored.revoked_at = datetime.now(timezone.utc)
    user = db.get(User, stored.user_id)
    return _issue_token_pair(db, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(data: RefreshRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(data.refresh_token)
    db.query(RefreshToken).filter(
        RefreshToken.token_hash == token_hash, RefreshToken.revoked_at.is_(None)
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()


@router.post("/google", response_model=Token)
def google_login(data: GoogleLoginRequest, db: Session = Depends(get_db)):
    try:
        payload = verify_google_id_token(data.id_token)
    except GoogleTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    google_sub = payload["sub"]
    email = payload["email"]

    user = db.query(User).filter(User.google_sub == google_sub).first()
    if user is None:
        user = db.query(User).filter(User.email == email).first()
        if user is not None:
            user.google_sub = google_sub  # cuenta con password ya existente: se vincula
        else:
            user = User(
                email=email,
                name=payload.get("name") or email.split("@")[0],
                password_hash=None,
                google_sub=google_sub,
            )
            db.add(user)
        db.commit()
        db.refresh(user)

    return _issue_token_pair(db, user)


@router.post("/forgot-password", status_code=status.HTTP_204_NO_CONTENT)
def forgot_password(data: ForgotPasswordRequest, db: Session = Depends(get_db)):
    # Siempre 204, exista o no el email: si no, se filtraría qué emails están
    # registrados a quien solo prueba direcciones al azar.
    user = db.query(User).filter(User.email == data.email).first()
    if user is not None:
        raw_token = new_opaque_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=datetime.now(timezone.utc)
                + timedelta(minutes=settings.reset_token_expire_minutes),
            )
        )
        db.commit()
        reset_link = f"{settings.frontend_url}/reset-password?token={raw_token}"
        send_password_reset_email(user.email, reset_link)


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
def reset_password(data: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(data.token)
    stored = (
        db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == token_hash).first()
    )

    if (
        stored is None
        or stored.used_at is not None
        or stored.expires_at < datetime.now(timezone.utc)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="El enlace no es válido o venció"
        )

    user = db.get(User, stored.user_id)
    user.password_hash = hash_password(data.new_password)
    stored.used_at = datetime.now(timezone.utc)
    # Restablecer la contraseña cierra cualquier sesión abierta en otro lado.
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None)
    ).update({"revoked_at": datetime.now(timezone.utc)})
    db.commit()
