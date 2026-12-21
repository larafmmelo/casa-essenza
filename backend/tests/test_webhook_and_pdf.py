import json
from types import SimpleNamespace

import pytest

from app.api import webhooks as webhooks_module
from app.models.user import UserRole
from app.services.webhook_service import sign_payload
from tests.helpers_billing import charge, subscribe

SECRET = "webhook-secret-for-tests-with-32-chars"


@pytest.fixture
def webhook_secret(monkeypatch) -> str:
    monkeypatch.setattr(webhooks_module, "get_settings", lambda: SimpleNamespace(payment_webhook_secret=SECRET))
    return SECRET


def post_event(client, event: dict, secret: str = SECRET, signature: str | None = None):
    body = json.dumps(event).encode("utf-8")
    header = signature if signature is not None else sign_payload(secret, body)
    return client.post(
        "/api/webhooks/payments",
        content=body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": header},
    )


def setup_retry(client, make_user, login_headers):
    make_user("gestor-webhook@example.com", role=UserRole.ADMIN)
    make_user("assinante-webhook@example.com")
    admin = login_headers("gestor-webhook@example.com")
    subscriber = login_headers("assinante-webhook@example.com")
    subscription = subscribe(client, subscriber, plan="COFFEE", frequency="MONTHLY")
    charge(client, admin, subscription["id"], "RETRY", "chave-webhook-retry")
    return admin, subscriber, subscription


def test_webhook_refuses_when_secret_is_not_configured(client) -> None:
    response = post_event(client, {"event_id": "evt-1", "type": "charge.updated", "idempotency_key": "x", "status": "APROVADO"}, secret=SECRET)

    assert response.status_code == 503


def test_webhook_rejects_missing_or_wrong_signature(client, webhook_secret) -> None:
    event = {"event_id": "evt-assinatura", "type": "charge.updated", "idempotency_key": "chave-x", "status": "APROVADO"}

    missing = client.post("/api/webhooks/payments", content=json.dumps(event).encode())
    wrong = post_event(client, event, secret="outro-segredo-que-nao-confere-32-chars")

    assert missing.status_code == 401
    assert wrong.status_code == 401


def test_valid_event_resolves_pending_retry(client, make_user, login_headers, webhook_secret) -> None:
    admin, subscriber, subscription = setup_retry(client, make_user, login_headers)
    event = {"event_id": "evt-aprova-1", "type": "charge.updated", "idempotency_key": "chave-webhook-retry", "status": "APROVADO"}

    response = post_event(client, event)

    assert response.status_code == 200
    assert response.json()["resultado"] == "processado"
    attempts = client.get(f"/api/subscriptions/{subscription['id']}/charges", headers=subscriber).json()
    assert attempts[-1]["status"] == "APROVADO"


def test_repeated_event_is_not_processed_twice(client, make_user, login_headers, webhook_secret) -> None:
    setup_retry(client, make_user, login_headers)
    event = {"event_id": "evt-duplicado", "type": "charge.updated", "idempotency_key": "chave-webhook-retry", "status": "APROVADO"}
    post_event(client, event)

    second = post_event(client, event)

    assert second.json()["resultado"] == "duplicado"


def test_event_for_unknown_charge_is_recorded_and_ignored(client, make_user, login_headers, webhook_secret) -> None:
    event = {"event_id": "evt-sem-cobranca", "type": "charge.updated", "idempotency_key": "chave-inexistente", "status": "FALHA"}

    response = post_event(client, event)

    assert response.json()["resultado"] == "ignorado"


def test_invalid_payload_with_valid_signature_returns_422(client, webhook_secret) -> None:
    body = json.dumps({"event_id": "evt-ruim", "type": "charge.updated", "status": "RETRY", "idempotency_key": "x"}).encode()
    response = client.post(
        "/api/webhooks/payments",
        content=body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": sign_payload(SECRET, body)},
    )

    assert response.status_code == 422


def test_failed_event_closes_pending_retry_as_failure(client, make_user, login_headers, webhook_secret) -> None:
    admin, subscriber, subscription = setup_retry(client, make_user, login_headers)
    event = {"event_id": "evt-falha-1", "type": "charge.updated", "idempotency_key": "chave-webhook-retry", "status": "FALHA"}

    post_event(client, event)

    attempts = client.get(f"/api/subscriptions/{subscription['id']}/charges", headers=subscriber).json()
    assert attempts[-1]["status"] == "FALHA"


def test_summary_pdf_is_served_to_owner_and_admin(client, make_user, login_headers, fixed_today) -> None:
    make_user("pdf-dono@example.com")
    make_user("pdf-admin@example.com", role=UserRole.ADMIN)
    owner = login_headers("pdf-dono@example.com")
    subscription = subscribe(client, owner, plan="DUO", frequency="ANNUAL")
    url = f"/api/subscriptions/{subscription['id']}/summary.pdf"

    owner_response = client.get(url, headers=owner)
    admin_response = client.get(url, headers=login_headers("pdf-admin@example.com"))

    for response in (owner_response, admin_response):
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert response.content.startswith(b"%PDF")
    assert "attachment" in owner_response.headers["content-disposition"]


def test_summary_pdf_is_hidden_from_other_subscribers(client, make_user, login_headers, fixed_today) -> None:
    make_user("pdf-owner2@example.com")
    make_user("pdf-intruso@example.com")
    subscription = subscribe(client, login_headers("pdf-owner2@example.com"))

    response = client.get(
        f"/api/subscriptions/{subscription['id']}/summary.pdf",
        headers=login_headers("pdf-intruso@example.com"),
    )

    assert response.status_code == 404
