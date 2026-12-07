import logging
import os
from urllib.parse import quote

import sentry_sdk
from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from sqlalchemy import text

from app.database import Base, engine
from app.routers import auth, ingredients, recipes

# Sin esto, un logger propio (p.ej. el de app/email.py) no imprime nada: no
# hay ningún handler configurado por default y el "handler de último recurso"
# de Python solo deja pasar WARNING o más grave.
logging.basicConfig(level=logging.INFO)

sentry_sdk.init(
    dsn=os.environ.get("SENTRY_DSN", ""),  # llega por el entorno; vacío = SDK apagado
    traces_sample_rate=1.0,
)

Base.metadata.create_all(bind=engine)


def _migrar_columnas_de_users() -> None:
    """`create_all` solo crea tablas nuevas, no altera una tabla `users` que ya
    existía antes de sumar login con Google. Sin Alembic en este proyecto, el
    ajuste mínimo (idempotente: correrlo de nuevo no rompe nada) se hace acá."""
    if engine.dialect.name != "postgresql":
        return
    with engine.begin() as conn:
        conn.execute(text("ALTER TABLE users ALTER COLUMN password_hash DROP NOT NULL"))
        conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS google_sub VARCHAR"))
        conn.execute(
            text(
                "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub "
                "ON users (google_sub)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verified "
                "BOOLEAN NOT NULL DEFAULT false"
            )
        )


_migrar_columnas_de_users()

app = FastAPI(title="Recetario API", docs_url=None)

app.include_router(auth.router)
app.include_router(recipes.router)
app.include_router(ingredients.router)

ICONOS_POR_ENTORNO = {"local": "🧑‍🍳", "qa": "🥘", "prod": "🍽️"}


def detectar_entorno() -> str:
    # Render inyecta RENDER_SERVICE_NAME con el nombre del servicio (ej.
    # "recetario-api-qa"); misma convención que detectarEntorno() del front,
    # que lee window.location.hostname en vez de esta variable.
    nombre = os.environ.get("RENDER_SERVICE_NAME", "")
    if "-qa" in nombre:
        return "qa"
    if "-prod" in nombre:
        return "prod"
    return "local"


@app.api_route("/health", methods=["GET", "HEAD"])
def health():
    entorno = detectar_entorno()
    return {
        "status": "ok",
        "commit": os.environ.get("RENDER_GIT_COMMIT", "local"),
        "entorno": entorno,
        "icono": ICONOS_POR_ENTORNO[entorno],
    }


@app.get("/api/version")
def version():
    commit = os.environ.get("RENDER_GIT_COMMIT", "local")
    entorno = detectar_entorno()
    return {
        "commit": commit[:7] if commit != "local" else commit,
        "entorno": entorno,
        "icono": ICONOS_POR_ENTORNO[entorno],
    }


@app.get("/docs", include_in_schema=False)
def swagger_ui():
    entorno = detectar_entorno()
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
        f'<text y=".9em" font-size="90">{ICONOS_POR_ENTORNO[entorno]}</text></svg>'
    )
    favicon = f"data:image/svg+xml,{quote(svg)}"
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Docs",
        swagger_favicon_url=favicon,
    )
