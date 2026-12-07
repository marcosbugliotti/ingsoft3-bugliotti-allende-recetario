import pytest
from fastapi import HTTPException

from app import rate_limit


def test_permite_hasta_el_maximo_de_intentos():
    for _ in range(3):
        rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)  # no debe lanzar


def test_frena_al_superar_el_maximo():
    for _ in range(3):
        rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)

    with pytest.raises(HTTPException) as exc:
        rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)

    assert exc.value.status_code == 429


def test_una_clave_no_afecta_a_otra():
    for _ in range(3):
        rate_limit.check_rate_limit("clave-a", max_attempts=3, window_seconds=60)

    rate_limit.check_rate_limit("clave-b", max_attempts=3, window_seconds=60)  # no debe lanzar


def test_los_intentos_viejos_fuera_de_la_ventana_se_descuentan(monkeypatch):
    ahora = [1000.0]
    monkeypatch.setattr(rate_limit.time, "time", lambda: ahora[0])

    for _ in range(3):
        rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)

    ahora[0] += 61  # pasó la ventana entera

    rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)  # no debe lanzar


def test_reset_rate_limits_limpia_todo():
    for _ in range(3):
        rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)

    rate_limit.reset_rate_limits()

    rate_limit.check_rate_limit("clave", max_attempts=3, window_seconds=60)  # no debe lanzar
