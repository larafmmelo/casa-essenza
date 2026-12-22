from datetime import datetime, timedelta, timezone

from app.services.login_limiter import MAX_FAILURES, login_limiter
from tests.helpers import TEST_PASSWORD

START = datetime(2027, 2, 1, 12, 0, tzinfo=timezone.utc)


def _login(client, email: str, password: str):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_repeated_wrong_passwords_block_further_attempts(client, make_user, monkeypatch) -> None:
    make_user("limite@example.com")
    monkeypatch.setattr("app.api.auth.now_utc", lambda: START)

    for _ in range(MAX_FAILURES):
        assert _login(client, "limite@example.com", "senha-errada").status_code == 401

    blocked = _login(client, "limite@example.com", TEST_PASSWORD)

    assert blocked.status_code == 429
    assert "Muitas tentativas" in blocked.json()["detail"]


def test_block_lifts_after_the_window(client, make_user, monkeypatch) -> None:
    make_user("janela@example.com")
    monkeypatch.setattr("app.api.auth.now_utc", lambda: START)
    for _ in range(MAX_FAILURES):
        _login(client, "janela@example.com", "senha-errada")

    monkeypatch.setattr("app.api.auth.now_utc", lambda: START + timedelta(minutes=16))

    assert _login(client, "janela@example.com", TEST_PASSWORD).status_code == 200


def test_successful_login_resets_the_counter(client, make_user, monkeypatch) -> None:
    make_user("reset@example.com")
    monkeypatch.setattr("app.api.auth.now_utc", lambda: START)
    for _ in range(MAX_FAILURES - 1):
        _login(client, "reset@example.com", "senha-errada")
    assert _login(client, "reset@example.com", TEST_PASSWORD).status_code == 200

    for _ in range(MAX_FAILURES - 1):
        _login(client, "reset@example.com", "senha-errada")

    assert _login(client, "reset@example.com", TEST_PASSWORD).status_code == 200


def test_limit_is_per_email_and_ignores_case(client, make_user, monkeypatch) -> None:
    make_user("caso@example.com")
    make_user("outro@example.com")
    monkeypatch.setattr("app.api.auth.now_utc", lambda: START)
    for _ in range(MAX_FAILURES):
        _login(client, "CASO@example.com", "senha-errada")

    assert _login(client, "caso@example.com", TEST_PASSWORD).status_code == 429
    assert _login(client, "outro@example.com", TEST_PASSWORD).status_code == 200


def test_limiter_is_not_shared_across_keys() -> None:
    login_limiter.record_failure("a@example.com", START)

    login_limiter.ensure_allowed("b@example.com", START)
