"""Cria o administrador inicial a partir de variáveis de ambiente.

Uso (a partir da pasta backend, com as migrações já aplicadas):
    python -m scripts.seed_admin

Variáveis: ADMIN_SEED_NAME, ADMIN_SEED_EMAIL e ADMIN_SEED_PASSWORD.
Pode ser executado várias vezes: se o administrador já existir, nada é alterado.
"""

import logging
import sys

from pydantic import ValidationError

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.schemas.auth import UserCreate
from app.services.user_service import ensure_admin

logger = logging.getLogger("seed_admin")


def main() -> int:
    settings = get_settings()
    if not (settings.admin_seed_name and settings.admin_seed_email and settings.admin_seed_password):
        logger.error(
            "Defina ADMIN_SEED_NAME, ADMIN_SEED_EMAIL e ADMIN_SEED_PASSWORD no ambiente ou no .env."
        )
        return 1

    try:
        admin_data = UserCreate(
            full_name=settings.admin_seed_name,
            email=settings.admin_seed_email,
            password=settings.admin_seed_password,
        )
    except ValidationError as error:
        logger.error("Dados do administrador inválidos: %s", error.errors()[0]["msg"])
        return 1

    with SessionLocal() as db:
        admin, created = ensure_admin(db, admin_data)

    if created:
        logger.info("Administrador criado: %s", admin.email)
    else:
        logger.info("Administrador já existe: %s (nada foi alterado)", admin.email)
    return 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main())
