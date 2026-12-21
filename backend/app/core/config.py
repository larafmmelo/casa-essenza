from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuração lida de variáveis de ambiente (ou do arquivo .env).

    Segredos nunca têm valor padrão no código: quando forem necessários,
    a aplicação deve falhar ao iniciar em vez de usar uma chave conhecida.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "CASA ESSENZA API"
    app_env: Literal["development", "test", "production"] = "development"
    # Lista em JSON no ambiente, ex.: CORS_ORIGINS='["http://localhost:5173"]'
    cors_origins: list[str] = ["http://localhost:5173"]

    # Caminho local do SQLite de desenvolvimento. Não contém segredos.
    database_url: str = "sqlite:///./casa_essenza.db"

    # Obrigatória: sem ela a aplicação não inicia. Mínimo de 32 caracteres para HS256.
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=1)

    # Usadas somente pelo seed do administrador inicial (scripts/seed_admin.py).
    admin_seed_name: str | None = None
    admin_seed_email: str | None = None
    admin_seed_password: str | None = None

    # Segredo HMAC dos webhooks simulados. Sem ele, o endpoint de webhook recusa requisições.
    payment_webhook_secret: str | None = Field(default=None, min_length=32)

    # Pasta das fotos do diário de degustação. Fica fora do Git.
    upload_dir: str = "uploads"


@lru_cache
def get_settings() -> Settings:
    # Cacheado para não reler o ambiente a cada requisição.
    return Settings()
