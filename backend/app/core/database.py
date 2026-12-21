from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings


class Base(DeclarativeBase):
    """Classe base de todos os modelos. Alembic lê o metadata daqui."""


def create_db_engine(database_url: str):
    # SQLite aceita uma conexão por thread por padrão; o FastAPI usa várias threads.
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


engine = create_db_engine(get_settings().database_url)
# expire_on_commit=False mantém os atributos disponíveis após o commit, para serialização.
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
