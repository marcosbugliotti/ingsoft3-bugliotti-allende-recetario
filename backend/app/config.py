from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    secret_key: str
    # Vida corta a propósito: la sesión larga la da el refresh token, no este.
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30
    reset_token_expire_minutes: int = 30
    verification_token_expire_hours: int = 48

    # Vacíos = esa integración queda apagada (sin romper nada): el router la nota
    # y responde 503 en vez de intentar usar una credencial que no existe.
    google_client_id: str = ""
    resend_api_key: str = ""
    email_from: str = "Recetario <no-reply@recetario.app>"
    frontend_url: str = "http://localhost:3000"


settings = Settings()
