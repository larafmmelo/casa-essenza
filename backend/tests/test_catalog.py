from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.models.user import UserRole

from app.models.product import Product, ProductType


def product_payload(producer_id: int, region_id: int, **overrides) -> dict:
    payload = {
        "product_type": "WINE",
        "name": "Vinho de Teste",
        "producer_id": producer_id,
        "region_id": region_id,
        "origin_country": "Portugal",
        "lot_or_vintage": "Safra 2022",
        "tasting_notes": ["Cereja"],
        "preparation": "Servir a 16 °C.",
        "acidity": 60, "body": 50, "sweetness": 20, "intensity": 40, "complexity": 55,
    }
    payload.update(overrides)
    return payload


def create_references(client: TestClient, admin_headers: dict) -> tuple[int, int]:
    producer = client.post("/api/producers", json={"name": "Produtor Teste"}, headers=admin_headers).json()
    region = client.post(
        "/api/regions", json={"name": "Região Teste", "country": "Brasil"}, headers=admin_headers
    ).json()
    return producer["id"], region["id"]


def test_catalog_list_is_public_and_hides_inactive_products(client, make_user, login_headers) -> None:
    make_user("admin@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin@example.com")
    producer_id, region_id = create_references(client, headers)
    visible = client.post("/api/products", json=product_payload(producer_id, region_id, name="Visível"), headers=headers).json()
    hidden = client.post("/api/products", json=product_payload(producer_id, region_id, name="Oculto"), headers=headers).json()
    client.delete(f"/api/products/{hidden['id']}", headers=headers)

    response = client.get("/api/products")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [visible["id"]]


def test_create_product_returns_nested_producer_and_region(client, make_user, login_headers) -> None:
    make_user("admin2@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin2@example.com")
    producer_id, region_id = create_references(client, headers)

    response = client.post("/api/products", json=product_payload(producer_id, region_id), headers=headers)

    assert response.status_code == 201
    body = response.json()
    assert body["producer"]["name"] == "Produtor Teste"
    assert body["region"]["name"] == "Região Teste"
    assert body["tasting_notes"] == ["Cereja"]


def test_subscriber_cannot_create_product(client, make_user, login_headers) -> None:
    make_user("assinante@example.com")
    make_user("admin3@example.com", role=UserRole.ADMIN)
    admin_headers = login_headers("admin3@example.com")
    producer_id, region_id = create_references(client, admin_headers)

    response = client.post(
        "/api/products",
        json=product_payload(producer_id, region_id),
        headers=login_headers("assinante@example.com"),
    )

    assert response.status_code == 403


def test_anonymous_cannot_create_product(client) -> None:
    response = client.post("/api/products", json=product_payload(1, 1))

    assert response.status_code == 401


def test_score_outside_0_to_100_is_rejected(client, make_user, login_headers) -> None:
    make_user("admin4@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin4@example.com")
    producer_id, region_id = create_references(client, headers)

    response = client.post(
        "/api/products", json=product_payload(producer_id, region_id, acidity=101), headers=headers
    )

    assert response.status_code == 422


def test_empty_tasting_notes_are_rejected(client, make_user, login_headers) -> None:
    make_user("admin5@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin5@example.com")
    producer_id, region_id = create_references(client, headers)

    response = client.post(
        "/api/products", json=product_payload(producer_id, region_id, tasting_notes=[]), headers=headers
    )

    assert response.status_code == 422


def test_unknown_producer_returns_404(client, make_user, login_headers) -> None:
    make_user("admin6@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin6@example.com")
    _, region_id = create_references(client, headers)

    response = client.post("/api/products", json=product_payload(999, region_id), headers=headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Produtor não encontrado."


def test_filter_by_product_type(client, make_user, login_headers) -> None:
    make_user("admin7@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin7@example.com")
    producer_id, region_id = create_references(client, headers)
    client.post("/api/products", json=product_payload(producer_id, region_id, name="Vinho X"), headers=headers)
    client.post(
        "/api/products",
        json=product_payload(producer_id, region_id, name="Café X", product_type="COFFEE"),
        headers=headers,
    )

    response = client.get("/api/products?product_type=COFFEE")

    assert [item["name"] for item in response.json()] == ["Café X"]


def test_list_is_paginated(client, make_user, login_headers) -> None:
    make_user("admin8@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin8@example.com")
    producer_id, region_id = create_references(client, headers)
    for name in ("Alfa", "Beta", "Gama"):
        client.post("/api/products", json=product_payload(producer_id, region_id, name=name), headers=headers)

    first_page = client.get("/api/products?limit=2&offset=0").json()
    second_page = client.get("/api/products?limit=2&offset=2").json()

    assert [item["name"] for item in first_page] == ["Alfa", "Beta"]
    assert [item["name"] for item in second_page] == ["Gama"]


def test_partial_update_changes_only_sent_fields(client, make_user, login_headers) -> None:
    make_user("admin9@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin9@example.com")
    producer_id, region_id = create_references(client, headers)
    product = client.post("/api/products", json=product_payload(producer_id, region_id), headers=headers).json()

    response = client.patch(f"/api/products/{product['id']}", json={"acidity": 90}, headers=headers)

    assert response.status_code == 200
    assert response.json()["acidity"] == 90
    assert response.json()["name"] == "Vinho de Teste"


def test_delete_deactivates_product(client, make_user, login_headers) -> None:
    make_user("admin10@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin10@example.com")
    producer_id, region_id = create_references(client, headers)
    product = client.post("/api/products", json=product_payload(producer_id, region_id), headers=headers).json()

    delete_response = client.delete(f"/api/products/{product['id']}", headers=headers)
    public_response = client.get(f"/api/products/{product['id']}")

    assert delete_response.status_code == 204
    assert public_response.status_code == 404


def test_duplicate_producer_name_returns_409(client, make_user, login_headers) -> None:
    make_user("admin11@example.com", role=UserRole.ADMIN)
    headers = login_headers("admin11@example.com")
    create_references(client, headers)

    response = client.post("/api/producers", json={"name": "Produtor Teste"}, headers=headers)

    assert response.status_code == 409


def test_database_rejects_score_out_of_range(session_factory: sessionmaker) -> None:
    from app.models.producer import Producer
    from app.models.region import Region

    with session_factory() as db:
        producer = Producer(name="Produtor Direto")
        region = Region(name="Região Direta", country="Brasil")
        db.add_all([producer, region])
        db.flush()
        db.add(
            Product(
                product_type=ProductType.COFFEE,
                name="Inválido",
                producer_id=producer.id,
                region_id=region.id,
                origin_country="Brasil",
                lot_or_vintage="Lote 1",
                tasting_notes=["Caramelo"],
                preparation="V60 padrão.",
                acidity=150, body=50, sweetness=50, intensity=50, complexity=50,
            )
        )
        try:
            db.commit()
            raised = False
        except IntegrityError:
            db.rollback()
            raised = True

    assert raised, "o banco precisa recusar valores fora de 0-100"

