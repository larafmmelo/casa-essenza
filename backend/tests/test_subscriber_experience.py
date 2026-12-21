from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.tasting import get_upload_root
from app.models.experience import BrewRecipe, PlaylistTrack
from app.models.user import UserRole
from app.services.pairing_service import Dish, FlavorPreference, Occasion, TimeOfDay, build_target_profile
from tests.helpers import TEST_PASSWORD
from tests.helpers_billing import subscribe

PROFILE = {"acidity": 80, "body": 60, "sweetness": 20, "intensity": 40, "complexity": 70}
START = datetime(2027, 1, 10, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def clock(monkeypatch) -> dict:
    """Relógio controlado: o teste avança o tempo mudando state['now']."""
    state = {"now": START}
    monkeypatch.setattr("app.api.boxes.now_utc", lambda: state["now"])
    return state


@pytest.fixture
def upload_root(client: TestClient, tmp_path):
    client.app.dependency_overrides[get_upload_root] = lambda: tmp_path
    yield tmp_path
    client.app.dependency_overrides.pop(get_upload_root, None)


def _auth(client: TestClient, email: str) -> dict:
    token = client.post("/api/auth/login", json={"email": email, "password": TEST_PASSWORD}).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin(client: TestClient, make_user) -> dict:
    make_user("admin@example.com", role=UserRole.ADMIN)
    return _auth(client, "admin@example.com")


def _product(client: TestClient, admin: dict, refs: dict, name: str, product_type: str, **attrs) -> dict:
    payload = {
        "product_type": product_type,
        "name": name,
        "producer_id": refs["producer_id"],
        "region_id": refs["region_id"],
        "origin_country": "Brasil",
        "lot_or_vintage": "Lote 1",
        "tasting_notes": ["Caramelo"],
        "preparation": "Preparo padrão.",
        "harmonization_suggestion": "Sugestão de teste.",
        **attrs,
    }
    response = client.post("/api/products", json=payload, headers=admin)
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def refs(client: TestClient, admin: dict) -> dict:
    producer = client.post("/api/producers", json={"name": "Produtor Experiência"}, headers=admin).json()
    region = client.post("/api/regions", json={"name": "Região Experiência", "country": "Brasil"}, headers=admin).json()
    return {"producer_id": producer["id"], "region_id": region["id"]}


@pytest.fixture
def catalog(client: TestClient, admin: dict, refs: dict) -> dict:
    """Ideal: 100% com o perfil de teste. Próximo: alto. Distante: muito baixo. Café ideal: 100%."""
    return {
        "ideal": _product(client, admin, refs, "Vinho Ideal", "WINE", **PROFILE),
        "proximo": _product(client, admin, refs, "Vinho Próximo", "WINE", **{**PROFILE, "acidity": 70}),
        "distante": _product(
            client, admin, refs, "Vinho Distante", "WINE",
            acidity=0, body=0, sweetness=100, intensity=100, complexity=0,
        ),
        "cafe": _product(client, admin, refs, "Café Ideal", "COFFEE", **PROFILE),
    }


@pytest.fixture
def subscriber(client: TestClient, make_user) -> dict:
    make_user("assinante@example.com")
    headers = _auth(client, "assinante@example.com")
    client.put("/api/palate-profile", json=PROFILE, headers=headers)
    return headers


def _curate(client: TestClient, admin: dict, subscription_id: int):
    return client.post(f"/api/subscriptions/{subscription_id}/boxes", headers=admin)


def _deliver(client: TestClient, admin: dict, box_id: int) -> None:
    for status in ("MONTADA", "EM_TRANSITO", "ENTREGUE"):
        response = client.post(f"/api/boxes/{box_id}/status", json={"status": status}, headers=admin)
        assert response.status_code == 200, response.text


def test_only_admin_curates_box(client, subscriber, catalog, make_user) -> None:
    subscription = subscribe(client, subscriber, plan="DUO")

    response = client.post(f"/api/subscriptions/{subscription['id']}/boxes", headers=subscriber)

    assert response.status_code == 403


def test_curation_requires_active_subscription(client, admin, subscriber, catalog) -> None:
    subscription = subscribe(client, subscriber, plan="DUO")
    client.post(f"/api/subscriptions/{subscription['id']}/pause", headers=subscriber)

    response = _curate(client, admin, subscription["id"])

    assert response.status_code == 409


def test_curation_requires_palate_profile(client, admin, make_user, catalog) -> None:
    make_user("sem-perfil@example.com")
    headers = _auth(client, "sem-perfil@example.com")
    subscription = subscribe(client, headers, plan="DUO")

    response = _curate(client, admin, subscription["id"])

    assert response.status_code == 409
    assert "perfil de paladar" in response.json()["detail"]


def test_duo_box_picks_best_match_per_type(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="DUO")

    box = _curate(client, admin, subscription["id"]).json()

    assert box["edition_number"] == 1
    assert box["status"] == "CURADA"
    assert box["swap_open"] is True
    picked = {item["product"]["id"] for item in box["items"]}
    assert picked == {catalog["ideal"]["id"], catalog["cafe"]["id"]}


def test_next_box_gets_next_edition(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    first = _curate(client, admin, subscription["id"]).json()
    _deliver(client, admin, first["id"])

    second = _curate(client, admin, subscription["id"]).json()

    assert second["edition_number"] == 2


def test_swap_within_window_accepts_compatible_substitute(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    item_id = box["items"][0]["id"]

    response = client.post(
        f"/api/boxes/{box['id']}/items/{item_id}/swap",
        json={"substitute_product_id": catalog["proximo"]["id"]},
        headers=subscriber,
    )

    assert response.status_code == 200
    assert response.json()["items"][0]["product"]["id"] == catalog["proximo"]["id"]


def test_swap_rejects_substitute_below_minimum_match(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()

    response = client.post(
        f"/api/boxes/{box['id']}/items/{box['items'][0]['id']}/swap",
        json={"substitute_product_id": catalog["distante"]["id"]},
        headers=subscriber,
    )

    assert response.status_code == 409
    assert "abaixo do mínimo" in response.json()["detail"]


def test_swap_is_refused_after_48_hours(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    clock["now"] = START + timedelta(hours=49)

    response = client.post(
        f"/api/boxes/{box['id']}/items/{box['items'][0]['id']}/swap",
        json={"substitute_product_id": catalog["proximo"]["id"]},
        headers=subscriber,
    )

    assert response.status_code == 409
    assert "48 horas" in response.json()["detail"]
    assert client.get(f"/api/boxes/{box['id']}", headers=subscriber).json()["swap_open"] is False


def test_swap_at_exactly_48_hours_is_still_allowed(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    clock["now"] = START + timedelta(hours=48)

    response = client.post(
        f"/api/boxes/{box['id']}/items/{box['items'][0]['id']}/swap",
        json={"substitute_product_id": catalog["proximo"]["id"]},
        headers=subscriber,
    )

    assert response.status_code == 200


def test_swap_rejects_other_product_type(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="DUO")
    box = _curate(client, admin, subscription["id"]).json()
    wine_item = next(i for i in box["items"] if i["product"]["product_type"] == "WINE")

    response = client.post(
        f"/api/boxes/{box['id']}/items/{wine_item['id']}/swap",
        json={"substitute_product_id": catalog["cafe"]["id"]},
        headers=subscriber,
    )

    assert response.status_code == 409


def test_swap_rejects_product_already_in_box(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()

    response = client.post(
        f"/api/boxes/{box['id']}/items/{box['items'][0]['id']}/swap",
        json={"substitute_product_id": catalog["ideal"]["id"]},
        headers=subscriber,
    )

    assert response.status_code == 409


def test_other_subscriber_cannot_see_or_swap_box(client, admin, subscriber, catalog, clock, make_user) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    make_user("outro@example.com")
    other = _auth(client, "outro@example.com")

    assert client.get(f"/api/boxes/{box['id']}", headers=other).status_code == 404
    swap = client.post(
        f"/api/boxes/{box['id']}/items/{box['items'][0]['id']}/swap",
        json={"substitute_product_id": catalog["proximo"]["id"]},
        headers=other,
    )
    assert swap.status_code == 404


def test_status_moves_forward_only(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()

    skipped = client.post(f"/api/boxes/{box['id']}/status", json={"status": "EM_TRANSITO"}, headers=admin)
    assert skipped.status_code == 409

    _deliver(client, admin, box["id"])
    after_delivery = client.post(f"/api/boxes/{box['id']}/status", json={"status": "ENTREGUE"}, headers=admin)
    assert after_delivery.status_code == 409

    history = client.get(f"/api/boxes/{box['id']}/status-history", headers=subscriber).json()
    assert [change["to_status"] for change in history] == ["CURADA", "MONTADA", "EM_TRANSITO", "ENTREGUE"]


def test_subscriber_cannot_change_box_status(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()

    response = client.post(f"/api/boxes/{box['id']}/status", json={"status": "MONTADA"}, headers=subscriber)

    assert response.status_code == 403


def test_tasting_requires_delivered_product(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    _curate(client, admin, subscription["id"])

    response = client.post(
        "/api/tasting-notes",
        json={"product_id": catalog["ideal"]["id"], "rating": 4},
        headers=subscriber,
    )

    assert response.status_code == 409


def test_tasting_entry_after_delivery_and_crud(client, admin, subscriber, catalog, clock) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    _deliver(client, admin, box["id"])

    created = client.post(
        "/api/tasting-notes",
        json={"product_id": catalog["ideal"]["id"], "rating": 4, "sensory_notes": "Frutado."},
        headers=subscriber,
    )
    assert created.status_code == 201, created.text
    entry_id = created.json()["id"]

    updated = client.patch(f"/api/tasting-notes/{entry_id}", json={"rating": 5}, headers=subscriber)
    listed = client.get("/api/tasting-notes", headers=subscriber).json()

    assert updated.json()["rating"] == 5
    assert [entry["id"] for entry in listed] == [entry_id]
    assert created.json()["has_photo"] is False


def test_tasting_rating_out_of_range_is_rejected(client, admin, subscriber, catalog, clock) -> None:
    response = client.post(
        "/api/tasting-notes",
        json={"product_id": catalog["ideal"]["id"], "rating": 6},
        headers=subscriber,
    )

    assert response.status_code == 422


def test_other_user_cannot_read_tasting_entry(client, admin, subscriber, catalog, clock, make_user) -> None:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    _deliver(client, admin, box["id"])
    entry_id = client.post(
        "/api/tasting-notes", json={"product_id": catalog["ideal"]["id"], "rating": 3}, headers=subscriber
    ).json()["id"]
    make_user("curioso@example.com")

    response = client.get(f"/api/tasting-notes/{entry_id}", headers=_auth(client, "curioso@example.com"))

    assert response.status_code == 404


JPEG = b"\xff\xd8\xff\xe0" + b"0" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def _entry_with_delivery(client, admin, subscriber, catalog) -> int:
    subscription = subscribe(client, subscriber, plan="WINE")
    box = _curate(client, admin, subscription["id"]).json()
    _deliver(client, admin, box["id"])
    return client.post(
        "/api/tasting-notes", json={"product_id": catalog["ideal"]["id"], "rating": 4}, headers=subscriber
    ).json()["id"]


def test_photo_accepts_jpeg_and_serves_it_back(client, admin, subscriber, catalog, clock, upload_root) -> None:
    entry_id = _entry_with_delivery(client, admin, subscriber, catalog)

    uploaded = client.post(
        f"/api/tasting-notes/{entry_id}/photo",
        files={"file": ("taca.jpg", JPEG, "image/jpeg")},
        headers=subscriber,
    )
    served = client.get(f"/api/tasting-notes/{entry_id}/photo", headers=subscriber)

    assert uploaded.status_code == 200
    assert uploaded.json()["has_photo"] is True
    assert served.status_code == 200
    assert served.headers["content-type"] == "image/jpeg"
    assert served.content == JPEG


def test_photo_detects_type_by_content_not_by_name(client, admin, subscriber, catalog, clock, upload_root) -> None:
    entry_id = _entry_with_delivery(client, admin, subscriber, catalog)

    fake = client.post(
        f"/api/tasting-notes/{entry_id}/photo",
        files={"file": ("foto.png", b"<html>nao e imagem</html>", "image/png")},
        headers=subscriber,
    )
    real_png = client.post(
        f"/api/tasting-notes/{entry_id}/photo",
        files={"file": ("foto.jpg", PNG, "image/jpeg")},
        headers=subscriber,
    )

    assert fake.status_code == 422
    assert real_png.status_code == 200


def test_photo_over_3_mb_is_rejected(client, admin, subscriber, catalog, clock, upload_root) -> None:
    entry_id = _entry_with_delivery(client, admin, subscriber, catalog)
    too_big = JPEG + b"0" * (3 * 1024 * 1024)

    response = client.post(
        f"/api/tasting-notes/{entry_id}/photo",
        files={"file": ("grande.jpg", too_big, "image/jpeg")},
        headers=subscriber,
    )

    assert response.status_code == 413
    assert list(upload_root.rglob("*")) == []


def test_deleting_entry_removes_photo_file(client, admin, subscriber, catalog, clock, upload_root) -> None:
    entry_id = _entry_with_delivery(client, admin, subscriber, catalog)
    client.post(
        f"/api/tasting-notes/{entry_id}/photo", files={"file": ("a.jpg", JPEG, "image/jpeg")}, headers=subscriber
    )
    stored = list(upload_root.rglob("*.jpg"))
    assert len(stored) == 1

    response = client.delete(f"/api/tasting-notes/{entry_id}", headers=subscriber)

    assert response.status_code == 204
    assert not stored[0].exists()


def test_pairing_is_public_and_returns_wine_and_coffee(client, admin, catalog) -> None:
    response = client.get(
        "/api/pairing/recommendations",
        params={"occasion": "JANTAR_SEXTA", "dish": "CARNE_VERMELHA", "time_of_day": "NOITE", "flavor": "INTENSO"},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["wine"]["product"]["id"] is not None
    assert body["coffee"]["product"]["id"] == catalog["cafe"]["id"]
    assert "Preferência de sabor: intenso." in body["wine"]["justification"]


def test_pairing_picks_the_product_closest_to_the_target(client, admin, refs) -> None:
    # Perfil alvo calculado à mão: LEVE (75/30/30/25/50) + TRABALHO_FOCADO (-15 complexidade, +5 intensidade)
    # + PEIXE (+15 acidez, -15 corpo) = acidez 90, corpo 15, doçura 30, intensidade 30, complexidade 35.
    leve = _product(client, admin, refs, "Vinho Leve", "WINE", acidity=90, body=15, sweetness=30, intensity=30, complexity=35)
    _product(client, admin, refs, "Vinho Pesado", "WINE", acidity=10, body=90, sweetness=80, intensity=90, complexity=90)

    response = client.get(
        "/api/pairing/recommendations",
        params={"occasion": "TRABALHO_FOCADO", "dish": "PEIXE", "time_of_day": "TARDE", "flavor": "LEVE"},
    )

    assert response.json()["wine"]["product"]["id"] == leve["id"]
    assert response.json()["wine"]["match_percent"] == 100
    assert response.json()["coffee"] is None


def test_target_profile_is_clamped_to_0_100() -> None:
    target, _ = build_target_profile(FlavorPreference.INTENSO, Occasion.JANTAR_SEXTA, Dish.CARNE_VERMELHA, TimeOfDay.NOITE)

    assert all(0 <= value <= 100 for value in target.values())
    assert target["body"] == 100


def test_brew_recipe_is_public_and_missing_recipe_is_404(client, admin, refs, session_factory: sessionmaker[Session]) -> None:
    coffee = _product(client, admin, refs, "Café com Receita", "COFFEE", **PROFILE)
    without = _product(client, admin, refs, "Café sem Receita", "COFFEE", **PROFILE)
    with session_factory() as db:
        db.add(BrewRecipe(
            product_id=coffee["id"], method="V60", coffee_grams=15, water_ml=250,
            steps=[{"name": "Pré-infusão", "seconds": 30, "water_ml": 40}],
        ))
        db.commit()

    ok = client.get(f"/api/products/{coffee['id']}/brew-recipe")
    missing = client.get(f"/api/products/{without['id']}/brew-recipe")

    assert ok.status_code == 200
    assert ok.json()["steps"][0]["seconds"] == 30
    assert missing.status_code == 404


def test_playlist_lists_only_requested_occasion(client, session_factory: sessionmaker[Session]) -> None:
    with session_factory() as db:
        db.add(PlaylistTrack(title="Demo A", artist="Artista fictício", occasion="JANTAR_SEXTA"))
        db.add(PlaylistTrack(title="Demo B", artist="Artista fictício", occasion="DOMINGO_CHUVOSO"))
        db.commit()

    response = client.get("/api/playlist/tracks", params={"occasion": "JANTAR_SEXTA"})

    assert response.status_code == 200
    assert [track["title"] for track in response.json()] == ["Demo A"]
    assert response.json()[0]["is_demonstration"] is True
