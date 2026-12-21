from fastapi.testclient import TestClient

from app.models.subscription import BillingFrequency, SubscriptionPlan
from app.models.user import UserRole
from app.services.pricing import build_quote
from tests.helpers_billing import charge, retry, subscribe


def setup_admin_and_subscriber(client: TestClient, make_user, login_headers):
    make_user("gestor-cobranca@example.com", role=UserRole.ADMIN)
    make_user("assinante-cobranca@example.com")
    admin = login_headers("gestor-cobranca@example.com")
    subscriber = login_headers("assinante-cobranca@example.com")
    subscription = subscribe(client, subscriber, plan="WINE", frequency="SEMIANNUAL")
    return admin, subscriber, subscription


def test_charge_requires_admin(client, make_user, login_headers, fixed_today) -> None:
    make_user("cobranca-nao-admin@example.com")
    headers = login_headers("cobranca-nao-admin@example.com")
    subscription = subscribe(client, headers)

    response = client.post(
        f"/api/subscriptions/{subscription['id']}/charges",
        json={"outcome": "APROVADO"},
        headers={**headers, "Idempotency-Key": "chave-nao-admin-001"},
    )

    assert response.status_code == 403


def test_charge_requires_idempotency_key(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)

    response = client.post(
        f"/api/subscriptions/{subscription['id']}/charges",
        json={"outcome": "APROVADO"},
        headers=admin,
    )

    assert response.status_code == 422


def test_approved_charge_amount_and_advances_cycle(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)

    response = charge(client, admin, subscription["id"], "APROVADO", "chave-aprovada-001")

    expected_amount = build_quote(SubscriptionPlan.WINE, BillingFrequency.SEMIANNUAL, fixed_today).cycle_total_cents
    assert response.status_code == 201
    assert response.json()["status"] == "APROVADO"
    assert response.json()["amount_cents"] == expected_amount
    next_date = client.get(f"/api/subscriptions/{subscription['id']}", headers=admin).json()["next_billing_date"]
    assert next_date == "2027-07-10"


def test_failed_charge_keeps_billing_date(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)

    response = charge(client, admin, subscription["id"], "FALHA", "chave-falha-001")

    assert response.json()["status"] == "FALHA"
    assert response.json()["failure_reason"]
    current = client.get(f"/api/subscriptions/{subscription['id']}", headers=admin).json()
    assert current["next_billing_date"] == "2027-01-10"


def test_retry_then_approval_closes_previous_attempt(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)
    charge(client, admin, subscription["id"], "RETRY", "chave-retry-001")

    approved = retry(client, admin, subscription["id"], "APROVADO", "chave-retry-002")

    attempts = client.get(f"/api/subscriptions/{subscription['id']}/charges", headers=admin).json()
    assert approved.status_code == 201
    assert [(a["attempt_number"], a["status"]) for a in attempts] == [(1, "FALHA"), (2, "APROVADO")]
    assert attempts[0]["failure_reason"].startswith("Encerrada pela tentativa 2")


def test_same_key_and_same_request_does_not_charge_twice(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)

    first = charge(client, admin, subscription["id"], "APROVADO", "chave-repetida-001")
    second = charge(client, admin, subscription["id"], "APROVADO", "chave-repetida-001")

    assert first.json()["id"] == second.json()["id"]
    attempts = client.get(f"/api/subscriptions/{subscription['id']}/charges", headers=admin).json()
    assert len(attempts) == 1


def test_same_key_with_different_outcome_is_rejected(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)
    charge(client, admin, subscription["id"], "APROVADO", "chave-conflito-001")

    response = charge(client, admin, subscription["id"], "FALHA", "chave-conflito-001")

    assert response.status_code == 409


def test_approval_moves_to_next_period_so_next_charge_is_not_a_duplicate(
    client, make_user, login_headers, fixed_today
) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)
    sub_id = subscription["id"]
    charge(client, admin, sub_id, "APROVADO", "chave-periodo-001")

    next_period = charge(client, admin, sub_id, "APROVADO", "chave-periodo-002")

    assert next_period.status_code == 201
    assert next_period.json()["billing_date"] == "2027-07-10"


def test_database_blocks_two_approved_charges_for_same_period(
    session_factory, make_user, login_headers, fixed_today
) -> None:
    import pytest
    from sqlalchemy.exc import IntegrityError

    from app.models.billing import ChargeAttempt, ChargeStatus
    from app.models.subscription import Subscription

    user = make_user("duplo-banco@example.com")
    with session_factory() as db:
        sub = Subscription(user_id=user.id, plan="WINE", frequency="MONTHLY", status="ATIVA", next_billing_date=fixed_today)
        db.add(sub)
        db.flush()
        for number, key in ((1, "chave-banco-001"), (2, "chave-banco-002")):
            db.add(
                ChargeAttempt(
                    subscription_id=sub.id,
                    billing_date=fixed_today,
                    attempt_number=number,
                    idempotency_key=key,
                    amount_cents=18900,
                    requested_outcome=ChargeStatus.APROVADO,
                    status=ChargeStatus.APROVADO,
                )
            )
        with pytest.raises(IntegrityError):
            db.commit()


def test_paused_subscription_cannot_be_charged(client, make_user, login_headers, fixed_today) -> None:
    admin, subscriber, subscription = setup_admin_and_subscriber(client, make_user, login_headers)
    client.post(f"/api/subscriptions/{subscription['id']}/pause", headers=subscriber)

    response = charge(client, admin, subscription["id"], "APROVADO", "chave-pausada-001")

    assert response.status_code == 409


def test_retry_without_pending_attempt_is_rejected(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)

    response = retry(client, admin, subscription["id"], "APROVADO", "chave-sem-pendencia-001")

    assert response.status_code == 409


def test_retry_limit_closes_charge_as_failure(client, make_user, login_headers, fixed_today) -> None:
    admin, _, subscription = setup_admin_and_subscriber(client, make_user, login_headers)
    sub_id = subscription["id"]
    charge(client, admin, sub_id, "RETRY", "chave-limite-001")
    retry(client, admin, sub_id, "RETRY", "chave-limite-002")
    retry(client, admin, sub_id, "RETRY", "chave-limite-003")

    blocked = retry(client, admin, sub_id, "APROVADO", "chave-limite-004")

    assert blocked.status_code == 409
    attempts = client.get(f"/api/subscriptions/{sub_id}/charges", headers=admin).json()
    assert attempts[-1]["status"] == "FALHA"
    assert attempts[-1]["failure_reason"].startswith("Limite de tentativas")


def test_charges_list_visible_to_owner_but_not_others(client, make_user, login_headers, fixed_today) -> None:
    admin, subscriber, subscription = setup_admin_and_subscriber(client, make_user, login_headers)
    charge(client, admin, subscription["id"], "APROVADO", "chave-lista-001")
    make_user("terceiro-cobranca@example.com")

    owner_view = client.get(f"/api/subscriptions/{subscription['id']}/charges", headers=subscriber)
    other_view = client.get(
        f"/api/subscriptions/{subscription['id']}/charges",
        headers=login_headers("terceiro-cobranca@example.com"),
    )

    assert owner_view.status_code == 200
    assert len(owner_view.json()) == 1
    assert other_view.status_code == 404
