import pytest

from app import google_auth


def test_sin_client_id_configurado_da_error(monkeypatch):
    monkeypatch.setattr(google_auth.settings, "google_client_id", "")

    with pytest.raises(google_auth.GoogleTokenError):
        google_auth.verify_google_id_token("cualquier-token")


def test_token_invalido_da_error(monkeypatch):
    monkeypatch.setattr(google_auth.settings, "google_client_id", "algun-client-id")

    def falla(*_a, **_k):
        raise ValueError("firma inválida")

    monkeypatch.setattr(google_auth.id_token, "verify_oauth2_token", falla)

    with pytest.raises(google_auth.GoogleTokenError):
        google_auth.verify_google_id_token("token-trucho")


def test_email_no_verificado_da_error(monkeypatch):
    monkeypatch.setattr(google_auth.settings, "google_client_id", "algun-client-id")
    monkeypatch.setattr(
        google_auth.id_token,
        "verify_oauth2_token",
        lambda *a, **k: {"sub": "g-1", "email": "a@a.com", "email_verified": False},
    )

    with pytest.raises(google_auth.GoogleTokenError):
        google_auth.verify_google_id_token("token-valido")


def test_token_valido_devuelve_el_payload(monkeypatch):
    monkeypatch.setattr(google_auth.settings, "google_client_id", "algun-client-id")
    payload = {"sub": "g-1", "email": "a@a.com", "email_verified": True}
    monkeypatch.setattr(google_auth.id_token, "verify_oauth2_token", lambda *a, **k: payload)

    assert google_auth.verify_google_id_token("token-valido") == payload
