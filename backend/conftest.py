import os

import pytest

# Los tests son unitarios: no se conectan a una base real. Se completan estas
# variables antes de importar cualquier módulo de `app`, porque `app.config.Settings`
# las exige y `app.database` crea el engine al importarse.
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key")


@pytest.fixture(autouse=True)
def _rate_limits_limpios():
    # El limitador vive en un dict a nivel de módulo: sin esto, tests que usan
    # el mismo email/IP se pisarían entre sí según el orden en que corran.
    from app.rate_limit import reset_rate_limits

    reset_rate_limits()
    yield
    reset_rate_limits()
