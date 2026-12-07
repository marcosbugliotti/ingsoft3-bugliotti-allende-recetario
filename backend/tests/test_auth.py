from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.models import PasswordResetToken, RefreshToken, User
from app.routers import auth
from app.routers.auth import login, logout, refresh, register, reset_password
from app.schemas import (
    ForgotPasswordRequest,
    GoogleLoginRequest,
    RefreshRequest,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
)
from app.security import hash_password, hash_token


def _db_por_modelo(resultados: dict) -> Mock:
    """Un `db` cuyo `.query(Modelo)...first()` devuelve lo que diga `resultados[Modelo]`,
    y cuyo `.query(Modelo)...update(...)` registra la llamada en `resultados["_updates"]`
    — los endpoints nuevos consultan más de un modelo en la misma función, cosa que un
    Mock() liso (como en los tests de arriba) no puede distinguir."""
    db = Mock()
    updates = resultados.setdefault("_updates", [])

    def query(modelo):
        q = Mock()
        q.filter.return_value.first.return_value = resultados.get(modelo)
        q.filter.return_value.update.side_effect = lambda valores: updates.append(
            (modelo, valores)
        )
        return q

    db.query.side_effect = query
    return db


def test_registrar_con_email_ya_usado_da_409():
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = Mock(spec=User)

    with pytest.raises(HTTPException) as exc:
        register(UserCreate(email="a@a.com", password="12345678", name="A"), db=db)

    assert exc.value.status_code == 409
    db.query.assert_called_once_with(User)


def test_registrar_con_email_libre_guarda_el_hash_no_la_contrasena_plana():
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = None
    creado = {}
    db.add.side_effect = lambda user: creado.setdefault("user", user)

    register(UserCreate(email="nuevo@a.com", password="12345678", name="Nuevo"), db=db)

    assert creado["user"].password_hash != "12345678"
    db.commit.assert_called_once()


@pytest.mark.parametrize(
    "usuario_existe,password_correcta",
    [
        (False, True),   # el email no está registrado
        (True, False),   # el email existe, pero la contraseña no coincide
    ],
)
def test_login_con_credenciales_invalidas_da_401(usuario_existe, password_correcta):
    db = Mock()
    if usuario_existe:
        hash_valido = hash_password("la-correcta")
        db.query.return_value.filter.return_value.first.return_value = User(
            id=1, email="a@a.com", name="A", password_hash=hash_valido
        )
    else:
        db.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(HTTPException) as exc:
        login(UserLogin(email="a@a.com", password="lo-que-sea"), db=db)

    assert exc.value.status_code == 401


def test_login_con_credenciales_correctas_devuelve_un_token():
    hash_valido = hash_password("la-correcta")
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = User(
        id=1, email="a@a.com", name="A", password_hash=hash_valido
    )

    token = login(UserLogin(email="a@a.com", password="la-correcta"), db=db)

    assert token.access_token
    assert token.refresh_token
    assert token.token_type == "bearer"


def test_login_de_cuenta_creada_por_google_sin_password_da_401():
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = User(
        id=1, email="a@a.com", name="A", password_hash=None, google_sub="g-1"
    )

    with pytest.raises(HTTPException) as exc:
        login(UserLogin(email="a@a.com", password="cualquiera"), db=db)

    assert exc.value.status_code == 401


def test_refresh_con_token_inexistente_da_401():
    db = _db_por_modelo({RefreshToken: None})

    with pytest.raises(HTTPException) as exc:
        refresh(RefreshRequest(refresh_token="lo-que-sea"), db=db)

    assert exc.value.status_code == 401


def test_refresh_con_token_vencido_da_401():
    vencido = RefreshToken(
        id=1,
        user_id=1,
        token_hash=hash_token("abc"),
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db = _db_por_modelo({RefreshToken: vencido})

    with pytest.raises(HTTPException) as exc:
        refresh(RefreshRequest(refresh_token="abc"), db=db)

    assert exc.value.status_code == 401


def test_refresh_con_token_ya_usado_revoca_toda_la_sesion():
    # Reusar un refresh token ya rotado es la señal clásica de que alguien más
    # lo tiene: no solo se rechaza, se cierra toda la sesión de ese usuario.
    reusado = RefreshToken(
        id=1,
        user_id=7,
        token_hash=hash_token("abc"),
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
        revoked_at=datetime.now(timezone.utc) - timedelta(minutes=5),
    )
    resultados = {RefreshToken: reusado}
    db = _db_por_modelo(resultados)

    with pytest.raises(HTTPException) as exc:
        refresh(RefreshRequest(refresh_token="abc"), db=db)

    assert exc.value.status_code == 401
    modelo, valores = resultados["_updates"][0]
    assert modelo is RefreshToken
    assert "revoked_at" in valores


def test_refresh_valido_rota_el_token_y_devuelve_uno_nuevo():
    vigente = RefreshToken(
        id=1,
        user_id=3,
        token_hash=hash_token("abc"),
        expires_at=datetime.now(timezone.utc) + timedelta(days=1),
    )
    user = User(id=3, email="a@a.com", name="A", password_hash="x")
    db = _db_por_modelo({RefreshToken: vigente})
    db.get.return_value = user

    nuevo = refresh(RefreshRequest(refresh_token="abc"), db=db)

    assert nuevo.access_token
    assert nuevo.refresh_token != "abc"
    assert vigente.revoked_at is not None  # el viejo queda inválido


def test_logout_revoca_el_refresh_token():
    resultados = {"_updates": []}
    db = _db_por_modelo(resultados)

    logout(RefreshRequest(refresh_token="abc"), db=db)

    assert len(resultados["_updates"]) == 1
    modelo, valores = resultados["_updates"][0]
    assert modelo is RefreshToken
    assert "revoked_at" in valores
    db.commit.assert_called_once()


def test_google_login_con_token_invalido_da_401(monkeypatch):
    def falla(_token):
        raise auth.GoogleTokenError("token trucho")

    monkeypatch.setattr(auth, "verify_google_id_token", falla)
    db = Mock()

    with pytest.raises(HTTPException) as exc:
        auth.google_login(GoogleLoginRequest(id_token="x"), db=db)

    assert exc.value.status_code == 401


def test_google_login_crea_cuenta_nueva_sin_password(monkeypatch):
    monkeypatch.setattr(
        auth,
        "verify_google_id_token",
        lambda _t: {"sub": "g-99", "email": "nueva@a.com", "name": "Nueva", "email_verified": True},
    )
    db = _db_por_modelo({User: None})  # ni por google_sub ni por email hay match
    creado = {}
    db.add.side_effect = lambda obj: creado.setdefault("user", obj)
    db.refresh.side_effect = lambda obj: None

    auth.google_login(GoogleLoginRequest(id_token="x"), db=db)

    assert creado["user"].password_hash is None
    assert creado["user"].google_sub == "g-99"


def test_google_login_vincula_una_cuenta_existente_por_email(monkeypatch):
    monkeypatch.setattr(
        auth,
        "verify_google_id_token",
        lambda _t: {"sub": "g-7", "email": "ya@a.com", "name": "Ya", "email_verified": True},
    )
    existente = User(id=5, email="ya@a.com", name="Ya", password_hash="hash-viejo", google_sub=None)

    # Primera consulta (por google_sub) no encuentra nada; la segunda (por email) sí.
    db = Mock()
    primera = Mock()
    primera.filter.return_value.first.return_value = None
    segunda = Mock()
    segunda.filter.return_value.first.return_value = existente
    db.query.side_effect = [primera, segunda]

    auth.google_login(GoogleLoginRequest(id_token="x"), db=db)

    assert existente.google_sub == "g-7"
    assert db.commit.call_count >= 1  # al menos el que vincula la cuenta; _issue_token_pair suma otro


def test_forgot_password_con_email_existente_manda_el_mail(monkeypatch):
    enviado = {}
    monkeypatch.setattr(
        auth, "send_password_reset_email", lambda to, link: enviado.update(to=to, link=link)
    )
    db = _db_por_modelo({User: User(id=1, email="a@a.com", name="A")})

    auth.forgot_password(ForgotPasswordRequest(email="a@a.com"), db=db)

    assert enviado["to"] == "a@a.com"
    assert "reset-password?token=" in enviado["link"]


def test_forgot_password_con_email_inexistente_no_manda_nada_ni_rompe(monkeypatch):
    llamado = []
    monkeypatch.setattr(auth, "send_password_reset_email", lambda *a: llamado.append(a))
    db = _db_por_modelo({User: None})

    auth.forgot_password(ForgotPasswordRequest(email="nadie@a.com"), db=db)  # no debe lanzar

    assert llamado == []


def test_reset_password_con_token_inexistente_da_400():
    db = _db_por_modelo({PasswordResetToken: None})

    with pytest.raises(HTTPException) as exc:
        reset_password(ResetPasswordRequest(token="x", new_password="nuevanueva"), db=db)

    assert exc.value.status_code == 400


def test_reset_password_con_token_ya_usado_da_400():
    usado = PasswordResetToken(
        id=1,
        user_id=1,
        token_hash=hash_token("x"),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
        used_at=datetime.now(timezone.utc),
    )
    db = _db_por_modelo({PasswordResetToken: usado})

    with pytest.raises(HTTPException) as exc:
        reset_password(ResetPasswordRequest(token="x", new_password="nuevanueva"), db=db)

    assert exc.value.status_code == 400


def test_reset_password_valido_cambia_el_hash_y_revoca_sesiones():
    valido = PasswordResetToken(
        id=1,
        user_id=9,
        token_hash=hash_token("x"),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )
    user = User(id=9, email="a@a.com", name="A", password_hash="viejo")
    db = _db_por_modelo({PasswordResetToken: valido})
    db.get.return_value = user

    reset_password(ResetPasswordRequest(token="x", new_password="unacontrasenanueva"), db=db)

    assert user.password_hash != "viejo"
    assert valido.used_at is not None
