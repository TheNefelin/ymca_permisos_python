import json

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
  DEBUG: bool = False

  DATABASE_URL: str
  TEST_DATABASE_URL: str | None = None

  # JSON array string: '["http://localhost:4200"]'
  CORS_ORIGINS: str = '["http://localhost:4200"]'

  # Valor público que el BFF entrega al navegador (nunca el secret).
  GOOGLE_CLIENT_ID: str = ""

  # Cookies de sesión
  COOKIE_SECURE: bool = False  # true cuando se sirva por HTTPS (producción)
  SESSION_EXPIRE_MINUTES: int = 720

  @property
  def cors_origins_list(self) -> list[str]:
    raw = self.CORS_ORIGINS.strip()
    if not raw:
      return []
    return json.loads(raw)

  model_config = SettingsConfigDict(
    env_file=".env",
    env_file_encoding="utf-8",
    case_sensitive=False,
    extra="ignore",
  )


settings = Settings()
