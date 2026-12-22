import os
from datetime import date

# Precisa vir antes de importar a aplicação: a configuração é lida na importação.
os.environ.setdefault("JWT_SECRET_KEY", "test-only-secret-key-with-more-than-32-characters")
os.environ.setdefault("DATABASE_URL", "sqlite://")

from collections.abc import Iterator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models.user import UserRole  # noqa: E402
from app.schemas.auth import UserCreate  # noqa: E402
from app.services.user_service import create_user  # noqa: E402

from tests.helpers import TEST_PASSWORD


@pytest.fixture
def session_factory() -> Iterator[sessionmaker[Session]]:
    # Um banco SQLite em memória por teste: nada vaza entre testes.
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    engine.dispose()


@pytest.fixture
def client(session_factory: sessionmaker[Session]) -> Iterator[TestClient]:
    app = create_app()

    def override_get_db() -> Iterator[Session]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)


@pytest.fixture
def make_user(session_factory: sessionmaker[Session]):
    """Cria um usuário direto no banco de teste e devolve o objeto criado."""

    def _make_user(email: str, role: UserRole = UserRole.ASSINANTE, password: str = TEST_PASSWORD):
        with session_factory() as db:
            data = UserCreate(full_name="Usuário de Teste", email=email, password=password)
            return create_user(db, data, role=role)

    return _make_user


@pytest.fixture
def login_headers(client: TestClient):
    """Faz login com um usuário já criado e devolve o cabeçalho Authorization."""

    def _login_headers(email: str, password: str = TEST_PASSWORD) -> dict[str, str]:
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login_headers


@pytest.fixture
def fixed_today(monkeypatch) -> date:
    """Fixa a data de hoje nas rotas que dependem dela, para que os ciclos sejam previsíveis."""
    today = date(2027, 1, 10)
    monkeypatch.setattr("app.api.subscriptions.today_utc", lambda: today)
    monkeypatch.setattr("app.api.simulator.today_utc", lambda: today)
    return today


@pytest.fixture(autouse=True)
def _reset_login_limiter():
    # O limitador guarda estado no processo: zera entre os testes para que um teste não afete o outro.
    from app.services.login_limiter import login_limiter

    login_limiter.clear()
    yield
    login_limiter.clear()
