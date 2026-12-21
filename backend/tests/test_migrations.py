from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_upgrade_head_creates_users_table_with_unique_email(tmp_path: Path) -> None:
    database_file = tmp_path / "migracao.db"
    backend_dir = Path(__file__).resolve().parents[1]
    alembic_config = Config(str(backend_dir / "alembic.ini"))
    alembic_config.set_main_option("script_location", str(backend_dir / "migrations"))
    alembic_config.set_main_option("sqlalchemy.url", f"sqlite:///{database_file}")

    command.upgrade(alembic_config, "head")

    engine = create_engine(f"sqlite:///{database_file}")
    inspector = inspect(engine)
    assert "users" in inspector.get_table_names()

    unique_email_indexes = [
        index for index in inspector.get_indexes("users")
        if index["column_names"] == ["email"] and index["unique"]
    ]
    assert unique_email_indexes, "e-mail precisa ter índice único no banco"
    engine.dispose()
