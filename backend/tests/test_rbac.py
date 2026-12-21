from fastapi.testclient import TestClient

from app.models.user import UserRole


def test_admin_can_list_users(client: TestClient, make_user, login_headers) -> None:
    make_user("admin@example.com", role=UserRole.ADMIN)
    make_user("assinante@example.com")

    response = client.get("/api/admin/users", headers=login_headers("admin@example.com"))

    assert response.status_code == 200
    emails = [user["email"] for user in response.json()]
    assert emails == ["admin@example.com", "assinante@example.com"]


def test_subscriber_gets_403_on_admin_route(client: TestClient, make_user, login_headers) -> None:
    make_user("comum@example.com")

    response = client.get("/api/admin/users", headers=login_headers("comum@example.com"))

    assert response.status_code == 403


def test_anonymous_gets_401_on_admin_route(client: TestClient) -> None:
    response = client.get("/api/admin/users")

    assert response.status_code == 401


def test_admin_list_never_exposes_password_hash(client: TestClient, make_user, login_headers) -> None:
    make_user("admin2@example.com", role=UserRole.ADMIN)

    response = client.get("/api/admin/users", headers=login_headers("admin2@example.com"))

    assert "password_hash" not in response.json()[0]


def test_admin_list_is_paginated(client: TestClient, make_user, login_headers) -> None:
    make_user("pagina@example.com", role=UserRole.ADMIN)
    make_user("pagina2@example.com")
    headers = login_headers("pagina@example.com")

    first_page = client.get("/api/admin/users?limit=1&offset=0", headers=headers).json()
    second_page = client.get("/api/admin/users?limit=1&offset=1", headers=headers).json()

    assert len(first_page) == len(second_page) == 1
    assert first_page[0]["email"] != second_page[0]["email"]


def test_admin_list_rejects_limit_above_maximum(client: TestClient, make_user, login_headers) -> None:
    make_user("limite@example.com", role=UserRole.ADMIN)

    response = client.get("/api/admin/users?limit=101", headers=login_headers("limite@example.com"))

    assert response.status_code == 422
