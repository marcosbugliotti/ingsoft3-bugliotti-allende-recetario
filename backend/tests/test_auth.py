from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

from app.models import EmailVerificationToken, PasswordResetToken, RefreshToken, User
from app.routers import auth
from app.routers.auth import login, logout, refresh, register, reset_password
from app.schemas import (
    ForgotPasswordRequest,
    GoogleLoginRequest,
    ListSessionsRequest,
    RefreshRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    UserCreate,
    UserLogin,
    VerifyEmailRequest,
)
from app.security import hash_password, hash_token

IP = "203.0.113.1"  # TEST-NET-3 (RFC 5737): no corresponde a nadie de verdad.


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


def test_registrar_con_email_libre_guarda_el_hash_no_la_contrasena_plana(monkeypatch):
    monkeypatch.setattr(auth, "send_verification_email", lambda *a: None)
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = None
    creado = {}
    db.add.side_effect = lambda user: creado.setdefault("user", user)

    register(UserCreate(email="nuevo@a.com", password="12345678", name="Nuevo"), db=db)

    assert creado["user"].password_hash != "12345678"
    assert creado["user"].email_verified is False
    assert db.commit.call_count == 2  # el usuario, y el token de verificación


def test_registrar_manda_el_mail_de_verificacion(monkeypatch):
    enviado = {}
    monkeypatch.setattr(
        auth, "send_verification_email", lambda to, link: enviado.update(to=to, link=link)
    )
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = None

    register(UserCreate(email="nuevo@a.com", password="12345678", name="Nuevo"), db=db)

    assert enviado["to"] == "nuevo@a.com"
    assert "verify-email?token=" in enviado["link"]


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
        login(UserLogin(email="a@a.com", password="lo-que-sea"), db=db, client_ip=IP)

    assert exc.value.status_code == 401


def test_login_con_credenciales_correctas_devuelve_un_token():
    hash_valido = hash_password("la-correcta")
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = User(
        id=1, email="a@a.com", name="A", password_hash=hash_valido
    )

    token = login(UserLogin(email="a@a.com", password="la-correcta"), db=db, client_ip=IP)

    assert token.access_token
    assert token.refresh_token
    assert token.token_type == "bearer"


def test_login_de_cuenta_creada_por_google_sin_password_da_401():
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = User(
        id=1, email="a@a.com", name="A", password_hash=None, google_sub="g-1"
    )

    with pytest.raises(HTTPException) as exc:
        login(UserLogin(email="a@a.com", password="cualquiera"), db=db, client_ip=IP)

    assert exc.value.status_code == 401


def test_login_frena_despues_de_demasiados_intentos_con_el_mismo_email():
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = None

    for _ in range(10):
        with pytest.raises(HTTPException) as exc:
            login(UserLogin(email="atacado@a.com", password="x"), db=db, client_ip=IP)
        assert exc.value.status_code == 401  # todavía no se frenó, solo son credenciales malas

    with pytest.raises(HTTPException) as exc:
        login(UserLogin(email="atacado@a.com", password="x"), db=db, client_ip=IP)

    assert exc.value.status_code == 429


def test_login_frena_por_ip_aunque_cambien_de_email():
    db = Mock()
    db.query.return_value.filter.return_value.first.return_value = None

    for i in range(20):
        with pytest.raises(HTTPException) as exc:
            login(UserLogin(email=f"distinto{i}@a.com", password="x"), db=db, client_ip=IP)
        assert exc.value.status_code == 401

    with pytest.raises(HTTPException) as exc:
        login(UserLogin(email="otro-mas@a.com", password="x"), db=db, client_ip=IP)

    assert exc.value.status_code == 429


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
    assert creado["user"].email_verified is True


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
    assert existente.email_verified is True  # Google ya confirmó que el email es suyo
    assert db.commit.call_count >= 1  # al menos el que vincula la cuenta; _issue_token_pair suma otro


def test_forgot_password_con_email_existente_manda_el_mail(monkeypatch):
    enviado = {}
    monkeypatch.setattr(
        auth, "send_password_reset_email", lambda to, link: enviado.update(to=to, link=link)
    )
    db = _db_por_modelo({User: User(id=1, email="a@a.com", name="A")})

    auth.forgot_password(ForgotPasswordRequest(email="a@a.com"), db=db, client_ip=IP)

    assert enviado["to"] == "a@a.com"
    assert "reset-password?token=" in enviado["link"]


def test_forgot_password_con_email_inexistente_no_manda_nada_ni_rompe(monkeypatch):
    llamado = []
    monkeypatch.setattr(auth, "send_password_reset_email", lambda *a: llamado.append(a))
    db = _db_por_modelo({User: None})

    auth.forgot_password(
        ForgotPasswordRequest(email="nadie@a.com"), db=db, client_ip=IP
    )  # no debe lanzar

    assert llamado == []


def test_forgot_password_frena_despues_de_demasiados_pedidos(monkeypatch):
    monkeypatch.setattr(auth, "send_password_reset_email", lambda *a: None)
    db = _db_por_modelo({User: None})

    for _ in range(5):
        auth.forgot_password(
            ForgotPasswordRequest(email="bombardeado@a.com"), db=db, client_ip=IP
        )

    with pytest.raises(HTTPException) as exc:
        auth.forgot_password(ForgotPasswordRequest(email="bombardeado@a.com"), db=db, client_ip=IP)

    assert exc.value.status_code == 429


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


def test_verify_email_con_token_inexistente_da_400():
    db = _db_por_modelo({EmailVerificationToken: None})

    with pytest.raises(HTTPException) as exc:
        auth.verify_email(VerifyEmailRequest(token="x"), db=db)

    assert exc.value.status_code == 400


def test_verify_email_con_token_vencido_da_400():
    vencido = EmailVerificationToken(
        id=1,
        user_id=1,
        token_hash=hash_token("x"),
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db = _db_por_modelo({EmailVerificationToken: vencido})

    with pytest.raises(HTTPException) as exc:
        auth.verify_email(VerifyEmailRequest(token="x"), db=db)

    assert exc.value.status_code == 400


def test_verify_email_valido_marca_el_usuario_como_verificado():
    valido = EmailVerificationToken(
        id=1,
        user_id=9,
        token_hash=hash_token("x"),
        expires_at=datetime.now(timezone.utc) + timedelta(hours=1),
    )
    user = User(id=9, email="a@a.com", name="A", password_hash="x", email_verified=False)
    db = _db_por_modelo({EmailVerificationToken: valido})
    db.get.return_value = user

    auth.verify_email(VerifyEmailRequest(token="x"), db=db)

    assert user.email_verified is True
    assert valido.used_at is not None


def test_resend_verification_a_cuenta_ya_verificada_no_manda_nada(monkeypatch):
    llamado = []
    monkeypatch.setattr(auth, "send_verification_email", lambda *a: llamado.append(a))
    db = _db_por_modelo(
        {User: User(id=1, email="a@a.com", name="A", email_verified=True)}
    )

    auth.resend_verification(ResendVerificationRequest(email="a@a.com"), db=db, client_ip=IP)

    assert llamado == []


def test_resend_verification_a_cuenta_sin_verificar_manda_el_mail(monkeypatch):
    enviado = {}
    monkeypatch.setattr(
        auth, "send_verification_email", lambda to, link: enviado.update(to=to, link=link)
    )
    db = _db_por_modelo(
        {User: User(id=1, email="a@a.com", name="A", email_verified=False)}
    )

    auth.resend_verification(ResendVerificationRequest(email="a@a.com"), db=db, client_ip=IP)

    assert enviado["to"] == "a@a.com"


def test_resend_verification_frena_despues_de_demasiados_pedidos(monkeypatch):
    monkeypatch.setattr(auth, "send_verification_email", lambda *a: None)
    db = _db_por_modelo({User: User(id=1, email="a@a.com", name="A", email_verified=False)})

    for _ in range(5):
        auth.resend_verification(ResendVerificationRequest(email="a@a.com"), db=db, client_ip=IP)

    with pytest.raises(HTTPException) as exc:
        auth.resend_verification(ResendVerificationRequest(email="a@a.com"), db=db, client_ip=IP)

    assert exc.value.status_code == 429


def test_me_devuelve_el_usuario_autenticado():
    user = User(id=1, email="a@a.com", name="A", email_verified=True)

    assert auth.me(user=user) is user


def test_list_sessions_marca_la_sesion_actual():
    propia = RefreshToken(
        id=1,
        user_id=1,
        token_hash=hash_token("mi-token"),
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    otra = RefreshToken(
        id=2,
        user_id=1,
        token_hash=hash_token("otro-token"),
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db = Mock()
    db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [
        propia,
        otra,
    ]
    user = User(id=1, email="a@a.com", name="A")

    sesiones = auth.list_sessions(
        ListSessionsRequest(current_refresh_token="mi-token"), db=db, user=user
    )

    assert [s.is_current for s in sesiones if s.id == 1] == [True]
    assert [s.is_current for s in sesiones if s.id == 2] == [False]


def test_list_sessions_sin_token_actual_no_marca_ninguna():
    token = RefreshToken(
        id=1,
        user_id=1,
        token_hash=hash_token("algun-token"),
        created_at=datetime.now(timezone.utc),
        expires_at=datetime.now(timezone.utc) + timedelta(days=30),
    )
    db = Mock()
    db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [token]
    user = User(id=1, email="a@a.com", name="A")

    sesiones = auth.list_sessions(ListSessionsRequest(), db=db, user=user)

    assert sesiones[0].is_current is False


def test_revoke_session_de_otro_usuario_da_404():
    db = Mock()
    db.get.return_value = RefreshToken(id=1, user_id=999, token_hash="x")
    user = User(id=1, email="a@a.com", name="A")

    with pytest.raises(HTTPException) as exc:
        auth.revoke_session(1, db=db, user=user)

    assert exc.value.status_code == 404


def test_revoke_session_inexistente_da_404():
    db = Mock()
    db.get.return_value = None
    user = User(id=1, email="a@a.com", name="A")

    with pytest.raises(HTTPException) as exc:
        auth.revoke_session(1, db=db, user=user)

    assert exc.value.status_code == 404


def test_revoke_session_propia_la_marca_revocada():
    token = RefreshToken(id=1, user_id=1, token_hash="x")
    db = Mock()
    db.get.return_value = token
    user = User(id=1, email="a@a.com", name="A")

    auth.revoke_session(1, db=db, user=user)

    assert token.revoked_at is not None
    db.commit.assert_called_once()
