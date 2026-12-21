from functools import lru_cache
from typing import Literal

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


@lru_cache
def get_settings() -> Settings:
    # Cacheado para não reler o ambiente a cada requisição.
    return Settings()
