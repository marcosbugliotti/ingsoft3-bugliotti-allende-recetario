from app import email


def test_sin_api_key_no_hace_ninguna_llamada_http(monkeypatch):
    monkeypatch.setattr(email.settings, "resend_api_key", "")
    llamado = []
    monkeypatch.setattr(email.httpx, "post", lambda *a, **k: llamado.append((a, k)))

    email.send_password_reset_email("a@a.com", "https://x/reset-password?token=abc")

    assert llamado == []


def test_con_api_key_llama_a_resend_con_el_link(monkeypatch):
    monkeypatch.setattr(email.settings, "resend_api_key", "re_123")

    class RespuestaFalsa:
        def raise_for_status(self):
            return None

    capturado = {}

    def post_falso(url, headers, json, timeout):
        capturado.update(url=url, headers=headers, json=json)
        return RespuestaFalsa()

    monkeypatch.setattr(email.httpx, "post", post_falso)

    email.send_password_reset_email("a@a.com", "https://x/reset-password?token=abc")

    assert capturado["url"] == email.RESEND_URL
    assert capturado["headers"]["Authorization"] == "Bearer re_123"
    assert capturado["json"]["to"] == ["a@a.com"]
    assert "token=abc" in capturado["json"]["html"]


def test_verificacion_sin_api_key_no_hace_ninguna_llamada_http(monkeypatch):
    monkeypatch.setattr(email.settings, "resend_api_key", "")
    llamado = []
    monkeypatch.setattr(email.httpx, "post", lambda *a, **k: llamado.append((a, k)))

    email.send_verification_email("a@a.com", "https://x/verify-email?token=abc")

    assert llamado == []


def test_verificacion_con_api_key_llama_a_resend_con_el_link(monkeypatch):
    monkeypatch.setattr(email.settings, "resend_api_key", "re_123")

    class RespuestaFalsa:
        def raise_for_status(self):
            return None

    capturado = {}
    monkeypatch.setattr(
        email.httpx,
        "post",
        lambda url, headers, json, timeout: capturado.update(json=json) or RespuestaFalsa(),
    )

    email.send_verification_email("a@a.com", "https://x/verify-email?token=abc")

    assert capturado["json"]["to"] == ["a@a.com"]
    assert "token=abc" in capturado["json"]["html"]
