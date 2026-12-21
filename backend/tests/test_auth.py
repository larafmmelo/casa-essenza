from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from tests.helpers import TEST_PASSWORD


def register(client: TestClient, email: str = "ana@example.com", password: str = TEST_PASSWORD):
    return client.post(
        "/api/auth/register",
        json={"full_name": "Ana Souza", "email": email, "password": password},
    )


def test_register_creates_subscriber_without_exposing_password(client: TestClient) -> None:
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "ana@example.com"
    assert body["role"] == "ASSINANTE"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_ignores_role_sent_by_client(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Tentativa de Escalada",
            "email": "escalada@example.com",
            "password": TEST_PASSWORD,
            "role": "ADMIN",
        },
    )

    assert response.status_code == 201
    assert response.json()["role"] == "ASSINANTE"


def test_register_normalizes_email_case_and_spaces(client: TestClient) -> None:
    response = register(client, email="  Ana@Example.COM ")

    assert response.status_code == 201
    assert response.json()["email"] == "ana@example.com"


def test_register_rejects_duplicate_email_case_insensitively(client: TestClient) -> None:
    register(client, email="dupla@example.com")

    response = register(client, email="DUPLA@example.com")

    assert response.status_code == 409
    assert response.json()["detail"] == "Já existe uma conta com este e-mail."


def test_register_rejects_short_password(client: TestClient) -> None:
    response = register(client, password="curta")

    assert response.status_code == 422


def test_register_rejects_invalid_email(client: TestClient) -> None:
    response = register(client, email="nao-e-um-email")

    assert response.status_code == 422


def test_login_returns_bearer_token(client: TestClient, make_user) -> None:
    make_user("login@example.com")

    response = client.post(
        "/api/auth/login",
        json={"email": "login@example.com", "password": TEST_PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_with_wrong_password_returns_401(client: TestClient, make_user) -> None:
    make_user("senha@example.com")

    response = client.post(
        "/api/auth/login",
        json={"email": "senha@example.com", "password": "senha-errada-999"},
    )

    assert response.status_code == 401


def test_login_unknown_email_has_same_response_as_wrong_password(client: TestClient, make_user) -> None:
    make_user("existe@example.com")

    wrong_password = client.post(
        "/api/auth/login",
        json={"email": "existe@example.com", "password": "senha-errada-999"},
    )
    unknown_email = client.post(
        "/api/auth/login",
        json={"email": "nao-existe@example.com", "password": "senha-errada-999"},
    )

    assert unknown_email.status_code == wrong_password.status_code == 401
    assert unknown_email.json() == wrong_password.json()


def test_me_returns_authenticated_user(client: TestClient, make_user, login_headers) -> None:
    make_user("eu@example.com")

    response = client.get("/api/auth/me", headers=login_headers("eu@example.com"))

    assert response.status_code == 200
    assert response.json()["email"] == "eu@example.com"


def test_me_without_token_returns_401(client: TestClient) -> None:
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_with_tampered_token_returns_401(client: TestClient, make_user, login_headers) -> None:
    make_user("adulterado@example.com")
    token = login_headers("adulterado@example.com")["Authorization"].removeprefix("Bearer ")
    tampered = token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB")

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tampered}"})

    assert response.status_code == 401


def test_me_with_expired_token_returns_401(client: TestClient, make_user) -> None:
    user = make_user("expirado@example.com")
    past = datetime.now(timezone.utc) - timedelta(minutes=5)
    expired = jwt.encode(
        {"sub": str(user.id), "iat": past - timedelta(minutes=60), "exp": past},
        "test-only-secret-key-with-more-than-32-characters",
        algorithm="HS256",
    )

    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"})

    assert response.status_code == 401


def test_me_returns_401_when_user_was_deleted(client: TestClient, make_user, login_headers, session_factory) -> None:
    from app.models.user import User

    user = make_user("removido@example.com")
    headers = login_headers("removido@example.com")
    with session_factory() as db:
        db.delete(db.get(User, user.id))
        db.commit()

    response = client.get("/api/auth/me", headers=headers)

    assert response.status_code == 401
