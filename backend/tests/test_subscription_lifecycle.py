from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.models.subscription import Subscription, SubscriptionStatus
from app.models.user import UserRole
from app.services.subscription_service import ALLOWED_TRANSITIONS
from tests.helpers_billing import subscribe


def test_subscribe_starts_active_with_first_charge_today(client, make_user, login_headers, fixed_today) -> None:
    make_user("ativa@example.com")

    body = subscribe(client, login_headers("ativa@example.com"), plan="COFFEE", frequency="SEMIANNUAL")

    assert body["status"] == "ATIVA"
    assert body["plan"] == "COFFEE"
    assert body["next_billing_date"] == fixed_today.isoformat()


def test_second_open_subscription_is_rejected(client, make_user, login_headers, fixed_today) -> None:
    make_user("duplicada@example.com")
    headers = login_headers("duplicada@example.com")
    subscribe(client, headers)

    response = client.post("/api/subscriptions", json={"plan": "WINE", "frequency": "MONTHLY"}, headers=headers)

    assert response.status_code == 409


def test_pause_resume_and_cancel_follow_allowed_transitions(client, make_user, login_headers, fixed_today) -> None:
    make_user("ciclo@example.com")
    headers = login_headers("ciclo@example.com")
    subscription = subscribe(client, headers)
    base = f"/api/subscriptions/{subscription['id']}"

    paused = client.post(f"{base}/pause", headers=headers)
    resumed = client.post(f"{base}/resume", headers=headers)
    canceled = client.post(f"{base}/cancel", headers=headers)

    assert paused.json()["status"] == "PAUSADA"
    assert resumed.json()["status"] == "ATIVA"
    assert canceled.json()["status"] == "CANCELADA"


def test_invalid_transitions_return_409(client, make_user, login_headers, fixed_today) -> None:
    make_user("invalido@example.com")
    headers = login_headers("invalido@example.com")
    subscription = subscribe(client, headers)
    base = f"/api/subscriptions/{subscription['id']}"

    resume_active = client.post(f"{base}/resume", headers=headers)
    client.post(f"{base}/cancel", headers=headers)
    pause_canceled = client.post(f"{base}/pause", headers=headers)
    resume_canceled = client.post(f"{base}/resume", headers=headers)

    assert resume_active.status_code == 409
    assert pause_canceled.status_code == 409
    assert resume_canceled.status_code == 409


def test_status_history_records_every_change_in_order(client, make_user, login_headers, fixed_today) -> None:
    make_user("historico@example.com")
    headers = login_headers("historico@example.com")
    subscription = subscribe(client, headers)
    base = f"/api/subscriptions/{subscription['id']}"
    client.post(f"{base}/pause", headers=headers)
    client.post(f"{base}/resume", headers=headers)

    history = client.get(f"{base}/status-history", headers=headers).json()

    assert [(item["from_status"], item["to_status"]) for item in history] == [
        (None, "ATIVA"),
        ("ATIVA", "PAUSADA"),
        ("PAUSADA", "ATIVA"),
    ]


def test_new_subscription_is_allowed_after_cancellation(client, make_user, login_headers, fixed_today) -> None:
    make_user("recomeca@example.com")
    headers = login_headers("recomeca@example.com")
    first = subscribe(client, headers)
    client.post(f"/api/subscriptions/{first['id']}/cancel", headers=headers)

    second = subscribe(client, headers, plan="DUO", frequency="ANNUAL")

    assert second["id"] != first["id"]
    assert second["status"] == "ATIVA"


def test_subscriber_cannot_see_another_subscription(client, make_user, login_headers, fixed_today) -> None:
    make_user("dono@example.com")
    make_user("intruso@example.com")
    subscription = subscribe(client, login_headers("dono@example.com"))

    response = client.get(
        f"/api/subscriptions/{subscription['id']}", headers=login_headers("intruso@example.com")
    )

    assert response.status_code == 404


def test_admin_can_read_any_subscription(client, make_user, login_headers, fixed_today) -> None:
    make_user("cliente@example.com")
    make_user("gestor@example.com", role=UserRole.ADMIN)
    subscription = subscribe(client, login_headers("cliente@example.com"))

    response = client.get(
        f"/api/subscriptions/{subscription['id']}", headers=login_headers("gestor@example.com")
    )

    assert response.status_code == 200


def test_list_returns_only_own_subscriptions(client, make_user, login_headers, fixed_today) -> None:
    make_user("lista@example.com")
    make_user("outra@example.com")
    subscribe(client, login_headers("lista@example.com"))
    subscribe(client, login_headers("outra@example.com"), plan="COFFEE")

    response = client.get("/api/subscriptions", headers=login_headers("lista@example.com"))

    assert len(response.json()) == 1
    assert response.json()[0]["plan"] == "WINE"


def test_anonymous_cannot_subscribe(client: TestClient) -> None:
    response = client.post("/api/subscriptions", json={"plan": "WINE", "frequency": "MONTHLY"})

    assert response.status_code == 401


def test_transition_table_keeps_canceled_as_final() -> None:
    assert ALLOWED_TRANSITIONS[SubscriptionStatus.CANCELADA] == frozenset()


def test_database_allows_only_one_open_subscription_per_user(session_factory: sessionmaker, make_user) -> None:
    user = make_user("indice@example.com")
    with session_factory() as db:
        db.add(Subscription(user_id=user.id, plan="WINE", frequency="MONTHLY", status="ATIVA", next_billing_date=date(2027, 1, 10)))
        db.commit()
        db.add(Subscription(user_id=user.id, plan="COFFEE", frequency="MONTHLY", status="PAUSADA", next_billing_date=date(2027, 1, 10)))
        with pytest.raises(IntegrityError):
            db.commit()

