from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.subscription import Subscription, SubscriptionStatus, SubscriptionStatusChange
from app.models.tasting import TastingEntry
from app.models.user import UserRole
from app.services import churn_service
from app.services.sommelier_service import tokenize
from tests.helpers import TEST_PASSWORD
from tests.helpers_billing import subscribe

PROFILE = {"acidity": 80, "body": 60, "sweetness": 20, "intensity": 40, "complexity": 70}
NOW = datetime(2027, 3, 1, 12, 0, tzinfo=timezone.utc)


def _auth(client: TestClient, email: str) -> dict:
    token = client.post("/api/auth/login", json={"email": email, "password": TEST_PASSWORD}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(client: TestClient, make_user) -> dict:
    make_user("admin@example.com", role=UserRole.ADMIN)
    return _auth(client, "admin@example.com")


@pytest.fixture
def refs(client: TestClient, admin: dict) -> dict:
    producer = client.post("/api/producers", json={"name": "Produtor Sommelier"}, headers=admin).json()
    region = client.post("/api/regions", json={"name": "Douro Teste", "country": "Portugal"}, headers=admin).json()
    return {"producer_id": producer["id"], "region_id": region["id"]}


def _product(client, admin, refs, name, product_type, notes, harmonization="", **attrs):
    payload = {
        "product_type": product_type, "name": name, **refs, "origin_country": "Portugal",
        "lot_or_vintage": "Safra 2021", "tasting_notes": notes, "preparation": "Servir fresco.",
        "harmonization_suggestion": harmonization, **(attrs or PROFILE),
    }
    response = client.post("/api/products", json=payload, headers=admin)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def catalog(client, admin, refs) -> dict:
    return {
        "riesling": _product(client, admin, refs, "Riesling Teste", "WINE", ["Limão siciliano", "Mineral"],
                             "Peixes leves e risoto de limão siciliano.",
                             acidity=85, body=25, sweetness=20, intensity=15, complexity=50),
        "syrah": _product(client, admin, refs, "Syrah Teste", "WINE", ["Amora", "Tabaco"],
                          "Carnes vermelhas grelhadas.",
                          acidity=55, body=85, sweetness=15, intensity=75, complexity=80),
        "cafe": _product(client, admin, refs, "Café Doce Teste", "COFFEE", ["Caramelo", "Chocolate"],
                         "Sobremesas de chocolate.",
                         acidity=30, body=60, sweetness=85, intensity=50, complexity=40),
    }


def test_tokenizer_removes_accents_and_case() -> None:
    assert tokenize("Risoto de LIMÃO e Doçura") == ["risoto", "de", "limao", "e", "docura"]


def test_sommelier_finds_wine_for_dish_and_type(client, admin, refs, catalog, make_user) -> None:
    make_user("assinante@example.com")
    response = client.post(
        "/api/sommelier/ask",
        json={"question": "Quero um vinho leve para risoto de limão siciliano."},
        headers=_auth(client, "assinante@example.com"),
    )

    body = response.json()
    assert response.status_code == 200
    assert body["mode"] == "demonstracao"
    assert body["insufficient_data"] is False
    assert body["sources"][0]["id"] == catalog["riesling"]["id"]
    assert all(source["product_type"] == "WINE" for source in body["sources"])


def test_sommelier_uses_sensory_hint_for_coffee(client, admin, refs, catalog, make_user) -> None:
    make_user("assinante@example.com")
    response = client.post(
        "/api/sommelier/ask",
        json={"question": "Qual café tem doçura elevada?"},
        headers=_auth(client, "assinante@example.com"),
    )

    assert response.json()["sources"][0]["id"] == catalog["cafe"]["id"]


def test_sommelier_says_when_catalog_has_no_data(client, admin, refs, catalog, make_user) -> None:
    make_user("assinante@example.com")
    response = client.post(
        "/api/sommelier/ask",
        json={"question": "Qual a previsão do tempo para amanhã?"},
        headers=_auth(client, "assinante@example.com"),
    )

    assert response.json()["insufficient_data"] is True
    assert response.json()["sources"] == []


def test_sommelier_declares_unsupported_criterion_instead_of_inventing(client, admin, refs, catalog, make_user) -> None:
    make_user("assinante@example.com")
    response = client.post(
        "/api/sommelier/ask",
        json={"question": "Qual café tem doçura elevada e pouco amargor?"},
        headers=_auth(client, "assinante@example.com"),
    )

    assert response.json()["unsupported_criteria"] == ["amargor"]
    assert "não registra amargor" in response.json()["answer"]


def test_sommelier_profile_question_uses_user_profile(client, admin, refs, catalog, make_user) -> None:
    make_user("perfil@example.com")
    headers = _auth(client, "perfil@example.com")
    client.put("/api/palate-profile", json={"acidity": 85, "body": 25, "sweetness": 20, "intensity": 15, "complexity": 50}, headers=headers)

    response = client.post("/api/sommelier/ask", json={"question": "Quais produtos combinam com meu perfil?"}, headers=headers)

    assert response.json()["sources"][0]["id"] == catalog["riesling"]["id"]
    assert "Compatibilidade com o seu perfil" in response.json()["answer"]


def test_sommelier_profile_question_without_profile_asks_to_configure(client, admin, refs, catalog, make_user) -> None:
    make_user("sem-perfil@example.com")
    response = client.post(
        "/api/sommelier/ask",
        json={"question": "Quais produtos combinam com meu perfil?"},
        headers=_auth(client, "sem-perfil@example.com"),
    )

    assert response.json()["insufficient_data"] is True


def test_sommelier_requires_authentication(client) -> None:
    response = client.post("/api/sommelier/ask", json={"question": "Qual vinho escolher?"})

    assert response.status_code == 401


def test_admin_metrics_are_admin_only(client, make_user) -> None:
    make_user("assinante@example.com")

    response = client.get("/api/admin/metrics", headers=_auth(client, "assinante@example.com"))

    assert response.status_code == 403


def test_admin_metrics_counts_subscriptions(client, admin, make_user) -> None:
    make_user("a@example.com")
    make_user("b@example.com")
    sub_a = subscribe(client, _auth(client, "a@example.com"), plan="WINE")
    subscribe(client, _auth(client, "b@example.com"), plan="COFFEE")
    client.post(f"/api/subscriptions/{sub_a['id']}/pause", headers=_auth(client, "a@example.com"))

    body = client.get("/api/admin/metrics", headers=admin).json()

    assert body["active_subscribers"] == 1
    assert body["paused_subscriptions"] == 1
    assert body["swap_rate_percent"] == 0


def test_product_ratings_are_averaged_and_ordered(client, admin, refs, catalog, make_user, session_factory) -> None:
    make_user("nota@example.com")
    user_id = client.get("/api/auth/me", headers=_auth(client, "nota@example.com")).json()["id"]
    with session_factory() as db:
        db.add_all([
            TastingEntry(user_id=user_id, product_id=catalog["riesling"]["id"], rating=5),
            TastingEntry(user_id=user_id, product_id=catalog["riesling"]["id"], rating=4),
            TastingEntry(user_id=user_id, product_id=catalog["cafe"]["id"], rating=3),
        ])
        db.commit()

    body = client.get("/api/admin/metrics/product-ratings", headers=admin).json()

    assert body[0] == {"product_id": catalog["riesling"]["id"], "name": "Riesling Teste", "average_rating": 4.5, "entries": 2}
    assert body[1]["average_rating"] == 3.0


def _risky_subscription(session_factory, user_id: int, paused_days_ago: int | None, negatives: int) -> int:
    with session_factory() as db:
        sub = Subscription(
            user_id=user_id, plan="WINE", frequency="MONTHLY",
            status=SubscriptionStatus.PAUSADA if paused_days_ago is not None else SubscriptionStatus.ATIVA,
            next_billing_date=NOW.date(),
        )
        db.add(sub)
        db.flush()
        if paused_days_ago is not None:
            db.add(SubscriptionStatusChange(
                subscription_id=sub.id, from_status=SubscriptionStatus.ATIVA,
                to_status=SubscriptionStatus.PAUSADA, changed_at=NOW - timedelta(days=paused_days_ago),
            ))
        for _ in range(negatives):
            db.add(TastingEntry(user_id=user_id, product_id=_any_product_id(db), rating=1, created_at=NOW - timedelta(days=5)))
        db.commit()
        return sub.id


def _any_product_id(db: Session) -> int:
    from app.models.product import Product
    return db.query(Product.id).first()[0]


def test_churn_rule_scores_pause_and_negative_ratings(client, admin, refs, catalog, make_user, session_factory) -> None:
    make_user("risco@example.com")
    user_id = client.get("/api/auth/me", headers=_auth(client, "risco@example.com")).json()["id"]
    sub_id = _risky_subscription(session_factory, user_id, paused_days_ago=45, negatives=2)

    with session_factory() as db:
        risks = churn_service.churn_risks(db, NOW)

    risk = next(r for r in risks if r.subscription_id == sub_id)
    assert risk.points == 4
    assert risk.level == "ALTO"
    assert len(risk.signals) == 2


def test_churn_rule_ignores_short_pause(client, admin, refs, catalog, make_user, session_factory) -> None:
    make_user("pausa-curta@example.com")
    user_id = client.get("/api/auth/me", headers=_auth(client, "pausa-curta@example.com")).json()["id"]
    sub_id = _risky_subscription(session_factory, user_id, paused_days_ago=10, negatives=0)

    with session_factory() as db:
        risks = churn_service.churn_risks(db, NOW)

    assert all(r.subscription_id != sub_id for r in risks)


def test_churn_endpoint_is_admin_only(client, make_user) -> None:
    make_user("assinante@example.com")

    response = client.get("/api/admin/churn-risk", headers=_auth(client, "assinante@example.com"))

    assert response.status_code == 403


def test_admin_lists_subscriptions_filtered_by_status(client, admin, make_user) -> None:
    make_user("c@example.com")
    sub = subscribe(client, _auth(client, "c@example.com"), plan="WINE")
    client.post(f"/api/subscriptions/{sub['id']}/pause", headers=_auth(client, "c@example.com"))

    paused = client.get("/api/admin/subscriptions", params={"status": "PAUSADA"}, headers=admin).json()
    active = client.get("/api/admin/subscriptions", params={"status": "ATIVA"}, headers=admin).json()

    assert [s["id"] for s in paused] == [sub["id"]]
    assert active == []
