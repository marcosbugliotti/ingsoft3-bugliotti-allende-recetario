# Sazia — guía para trabajar en este repo

Ex "Recetario" (ingsoft3). **Ya no es una entrega de facultad**: no hay más TPs, profesores ni requisitos formales que cumplir. Es un proyecto personal en curso. Eso sí — la idea explícita es **mantener el nivel de rigor ya alcanzado** (tests, cobertura, CI/CD, revisiones de seguridad) como buena práctica propia, no porque alguien lo exija. No bajar la vara solo porque "ya no hay nota".

## Estado de la migración de nombre (en curso)

El proyecto se está renombrando de "Recetario" a **Sazia**, con dominio propio `mysazia.com` (confirmado libre por DNS, pendiente de compra en Cloudflare). Al momento de escribir esto:
- ✅ Carpeta local movida a `C:\Users\marco\OneDrive\Escritorio\sazia` (antes vivía anidada en `facultad marcos\5sem2\ing 3\...`).
- ⬜ Pendiente: renombrar el repo de GitHub a `sazia` + pasarlo a privado, recrear los 4 servicios de Render (`sazia-api-qa/prod`, `sazia-front-qa/prod`), comprar y conectar `mysazia.com`, verificar el dominio en Resend, actualizar los "Authorized JavaScript origins" en Google Cloud, y el rename de código en sí (título, manifest PWA, `FastAPI(title=...)`, copys de mail, prefijos de `localStorage`, link del footer, README).
- Hay un runbook detallado con el orden exacto de estos pasos (el orden importa: ver la nota de GHCR+privacidad abajo): https://claude.ai/artifact/S4SrGPgUXKbRMAqBKseidT — checklist con checkbox que se van tildando a medida que se hace cada paso.

## Stack

FastAPI + SQLAlchemy + Postgres 16 (backend) · React 19 + React Router 7 + Vite 8, PWA con `vite-plugin-pwa` (frontend) · Docker Compose para desarrollo local.

## Convenciones de git/PR

- **Nunca** agregar atribución de Claude (`Co-Authored-By`, "Generated with Claude", etc.) en commits ni PRs de este repo — regla establecida.
- La costumbre de cerrar cada TP con un tag `vN.0.0` + release de GitHub queda reemplazada por el esquema de la sección **Versionado y changelog** más abajo.

## Versionado y changelog (reemplaza el "un tag por TP")

El historial de PRs mergeadas no es algo que el usuario vaya a revisar seguido — no sirve como "changelog". En su lugar:

- **Tags semánticos** (`vMAJOR.MINOR.PATCH`) en **hitos reales**, no en cada PR: un conjunto de features relacionadas que ya están probadas y mergeadas (ej. "overhaul de auth completo", "rebrand a Sazia"). No tagear por costumbre ni por calendario.
- Al tagear, crear el release con notas autogeneradas: `gh release create vX.Y.Z --generate-notes` (opcionalmente con `--title` descriptivo). Esto arma automáticamente una página de **GitHub Releases** con el resumen de cada hito — es la que hay que mirar para ver "qué se hizo", no la lista de PRs.
- `decisiones.md` sigue existiendo pero como **log liviano de decisiones técnicas no obvias** (tipo ADR corto: una entrada por decisión rara/discutible, con el *por qué*), no como narración día a día de una entrega.
- `evidencias.md` era específicamente evidencia para un profesor — ya no tiene destinatario, se puede dejar de alimentar (no hace falta borrarlo).
- Lo pendiente sigue viviendo en **GitHub Issues** (ya hay un backlog armado con labels `epic`/`story`/`task`) — no crear un TODO.md aparte.

## Testing

- Backend: pytest con tests unitarios por **llamada directa a función + `Mock()`** (sin `TestClient`/capa HTTP) — es la convención establecida, seguir usándola.
- Gate de cobertura: `--cov-fail-under=80`, impuesto en el `ENTRYPOINT` del stage `test` de `backend/Dockerfile` (lo corre el job `build-backend` de CI).
- Frontend: Vitest para unidad, Playwright para `frontend/e2e/api.spec.js` (integración contra la API de QA) y `frontend/e2e/recetas.spec.js` (e2e de browser contra QA) — corridos por los jobs `integracion`/`e2e` de CI.
- `backend/conftest.py` fija `DATABASE_URL=sqlite:///:memory:` + `SECRET_KEY` para tests, y tiene un fixture `autouse` que resetea el rate limiter en memoria entre tests (`reset_rate_limits()`).

**Comandos para correr antes de dar algo por terminado:**
```
cd backend && pytest --cov --cov-report=term-missing --cov-fail-under=80 -q
cd frontend && npx vitest run && npm run build
```

**Filosofía, no solo el número**: el objetivo de cada feature nueva no es "llegar al 80/95% de cobertura", es que los tests **realmente validen** el comportamiento — casos borde, errores esperados, el camino feliz y al menos un camino de falla. Al trabajar en cualquier feature, pensar activa y constantemente en qué se le puede sumar o mejorar a las tres capas (unitarios, integración, e2e), no solo agregar el mínimo para que el gate de CI no rompa. Si una feature toca un flujo de usuario real (login, checkout de algo, etc.), vale la pena preguntarse si necesita también cobertura de e2e, no solo unitaria.

## Probar una PR en local, a mano (no solo los tests automáticos)

Para poder clickear la app con el navegador, no solo correr tests:

```
docker compose up -d --build
docker compose exec backend python -m app.seed
```

- Frontend: http://localhost:3000 — backend: http://localhost:8888
- `app/seed.py` es **idempotente** (correrlo de nuevo no duplica nada) y crea:
  - un usuario demo ya verificado: `demo@sazia.local` / `demo1234`
  - 3 recetas de ejemplo (2 públicas, 1 privada) con ingredientes y cantidades reales
- **Gotcha ya pisado**: el contenedor `frontend` sirve un **build estático** (nginx), no un dev server. Un cambio de JSX no se ve si no corrés `docker compose up -d --build frontend` de nuevo (no alcanza con reiniciar el contenedor).
- Si se agregan campos/tablas nuevas al modelo, actualizar `app/seed.py` para que los datos de ejemplo los sigan cubriendo — si no, el seed queda desactualizado silenciosamente.

## Sin Alembic

No hay migraciones formales. Un cambio de esquema sobre una tabla **ya deployada** necesita un bloque de SQL crudo, idempotente, a mano en `backend/app/main.py` (función `_migrar_columnas_de_users()`), corrido después de `Base.metadata.create_all(bind=engine)`, guardado detrás de `if engine.dialect.name != "postgresql": return` para no afectar el SQLite en memoria de los tests.

## Gotcha: DateTime + Postgres + timezone

Una columna declarada como `Column(DateTime)` a secas vuelve **naive** al leerla de Postgres, aunque se haya guardado un valor aware. Compararla contra `datetime.now(timezone.utc)` tira `TypeError: can't compare offset-naive and offset-aware datetimes`. Los tests con `Mock()` **no lo detectan** (no tocan Postgres real) — solo aparece en Docker/prod. Siempre declarar `Column(DateTime(timezone=True), ...)`.

## Arquitectura de deploy (no es lo típico de Render)

GitHub Actions construye y pushea imágenes Docker a GHCR (`ghcr.io/${{ github.repository }}-backend:sha-<sha>`, ídem `-frontend` — el path se arma solo a partir de `github.repository`, así que sigue el nombre del repo automáticamente si se renombra). Después llama a un **Render Deploy Hook** (secrets `RENDER_HOOK_API_QA`, `RENDER_HOOK_FRONT_QA`, `RENDER_HOOK_API_PROD`, `RENDER_HOOK_FRONT_PROD`) pasándole la imagen exacta por query param `imgURL`. **No es el autodeploy nativo de Render conectado a git** — Render solo corre la imagen que el hook le indica.

- Las env vars de runtime (`RESEND_API_KEY`, `GOOGLE_CLIENT_ID`, `FRONTEND_URL`, `DATABASE_URL`, `SECRET_KEY`, `EMAIL_FROM`, etc.) viven en la pestaña **Environment de cada servicio de Render**, no en los secrets de GitHub Actions (ahí solo están las 4 URLs de deploy hook + el token de GitHub).
- Orden del pipeline: `build-backend`/`build-frontend` → `deploy-qa` (+smoke test) → `integracion` (Playwright contra la API de QA) → `e2e` (Playwright browser contra QA) → `deploy-prod` (gate de aprobación manual) +smoke test.
- Branch protection en `main` exige los checks `build-backend`+`build-frontend`, `enforce_admins: true`.
- **Gotcha ya comprobado una vez**: renombrar el campo "Name" de un servicio de Render **no cambia** su subdominio `.onrender.com` ya asignado.
- Los paquetes de GHCR pueden "heredar" la visibilidad del repo o quedar fijados aparte — importante si el repo pasa a privado: fijarlos en Public primero, o el pull de Render se puede romper.

## Servicios externos y dónde vive su config

- **Resend** (mail de reset de contraseña + verificación de email): `RESEND_API_KEY` + `EMAIL_FROM`, como env vars de Render por entorno. Sin key configurada, loguea el link en vez de mandarlo (`app/email.py`) — es degradación intencional, no un bug.
- **Google Sign-In**: `GOOGLE_CLIENT_ID` (backend) / `VITE_GOOGLE_CLIENT_ID` (frontend — ojo, Vite la hornea en build time, cambiarla implica rebuildear y redeployar el frontend, no alcanza con tocar la env var en caliente).

## Diseño de seguridad/auth (patrones ya establecidos, mantenerlos)

- Rotación de refresh tokens con detección de reuso: si un refresh token ya revocado se vuelve a presentar (señal de robo), se revocan **todos** los refresh tokens activos de ese usuario, no solo el reusado.
- Tokens opacos (`secrets.token_urlsafe`), solo se guarda su hash SHA256 — nunca el valor crudo de un refresh/reset/verification token.
- Rate limiting en memoria (`app/rate_limit.py`) — seguro **solo** porque el backend corre single-process (sin `--workers` en el `ENTRYPOINT` de uvicorn). Si eso cambia alguna vez, esto necesita pasar a Redis o similar.
- La IP del cliente se lee primero de `X-Forwarded-For` (`app/deps.py::get_client_ip`) porque Render actúa como proxy inverso.
- La verificación de email es **no bloqueante** a propósito (no impide loguearse) — decisión de UX, no descuido.

## Diseño visual del frontend

Ver `frontend/CLAUDE.md` — paleta, tipografía, breakpoints, componentes reutilizables y la regla de no romper selectores de los tests e2e. No duplicar esa guía acá.

## Pendientes conocidos (no urgentes)

- `infra/` (Terraform, ambiente "preprod" con Neon+Render) está **confirmado dado de baja** — de un TP viejo, sin recursos vivos. Se puede borrar sin culpa en una limpieza futura.
- `docker-compose.registry.yml` tiene tags de imagen (`v0.1.0`) que ya no coinciden con lo que CI publica hoy — bug preexistente, no urgente.
- 7 alertas de seguridad de Dependabot abiertas + PR #185 (bump de dependencia) — mantenimiento de rutina.
