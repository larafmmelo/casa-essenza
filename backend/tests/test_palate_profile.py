from fastapi.testclient import TestClient

from app.models.user import UserRole

from app.services.palate_service import compute_match_percent

PROFILE = {"acidity": 80, "body": 60, "sweetness": 20, "intensity": 40, "complexity": 70}


def setup_catalog(client: TestClient, admin_headers: dict) -> None:
    producer = client.post("/api/producers", json={"name": "Produtor Palato"}, headers=admin_headers).json()
    region = client.post(
        "/api/regions", json={"name": "Região Palato", "country": "Brasil"}, headers=admin_headers
    ).json()
    base = {
        "producer_id": producer["id"],
        "region_id": region["id"],
        "origin_country": "Brasil",
        "lot_or_vintage": "Lote 1",
        "tasting_notes": ["Caramelo"],
        "preparation": "Preparo padrão.",
    }
    products = [
        {"name": "Mais próximo", "product_type": "WINE", "acidity": 60, "body": 60, "sweetness": 40, "intensity": 40, "complexity": 50},
        {"name": "Mais distante", "product_type": "WINE", "acidity": 0, "body": 0, "sweetness": 100, "intensity": 100, "complexity": 0},
        {"name": "Café combinando", "product_type": "COFFEE", "acidity": 80, "body": 60, "sweetness": 20, "intensity": 40, "complexity": 70},
        {"name": "Inativo", "product_type": "WINE", "acidity": 80, "body": 60, "sweetness": 20, "intensity": 40, "complexity": 70},
    ]
    created = [client.post("/api/products", json={**base, **item}, headers=admin_headers).json() for item in products]
    client.delete(f"/api/products/{created[3]['id']}", headers=admin_headers)


def test_profile_is_not_configured_until_saved(client: TestClient, make_user, login_headers) -> None:
    make_user("novo@example.com")

    response = client.get("/api/palate-profile", headers=login_headers("novo@example.com"))

    assert response.status_code == 404


def test_put_creates_then_updates_profile(client: TestClient, make_user, login_headers) -> None:
    make_user("perfil@example.com")
    headers = login_headers("perfil@example.com")

    created = client.put("/api/palate-profile", json=PROFILE, headers=headers)
    updated = client.put("/api/palate-profile", json={**PROFILE, "body": 95}, headers=headers)
    read_back = client.get("/api/palate-profile", headers=headers)

    assert created.status_code == 200
    assert updated.json()["body"] == 95
    assert read_back.json()["body"] == 95
    assert read_back.json()["updated_at"]


def test_profile_rejects_score_out_of_range(client: TestClient, make_user, login_headers) -> None:
    make_user("fora@example.com")

    response = client.put(
        "/api/palate-profile", json={**PROFILE, "sweetness": -1}, headers=login_headers("fora@example.com")
    )

    assert response.status_code == 422


def test_profile_endpoints_require_authentication(client: TestClient) -> None:
    assert client.get("/api/palate-profile").status_code == 401
    assert client.put("/api/palate-profile", json=PROFILE).status_code == 401
    assert client.get("/api/palate-profile/matches").status_code == 401


def test_matches_require_a_configured_profile(client: TestClient, make_user, login_headers) -> None:
    make_user("semperfil@example.com")

    response = client.get("/api/palate-profile/matches", headers=login_headers("semperfil@example.com"))

    assert response.status_code == 404


def test_matches_are_sorted_by_percent_and_exclude_inactive(client: TestClient, make_user, login_headers) -> None:
    make_user("admin-palato@example.com", role=UserRole.ADMIN)
    admin_headers = login_headers("admin-palato@example.com")
    setup_catalog(client, admin_headers)
    make_user("sommelier@example.com")
    headers = login_headers("sommelier@example.com")
    client.put("/api/palate-profile", json=PROFILE, headers=headers)

    response = client.get("/api/palate-profile/matches", headers=headers)

    assert response.status_code == 200
    matches = response.json()
    names = [item["product"]["name"] for item in matches]
    assert names == ["Café combinando", "Mais próximo", "Mais distante"]
    assert "Inativo" not in names
    percents = [item["match_percent"] for item in matches]
    assert percents == sorted(percents, reverse=True)
    assert percents[0] == 100


def test_matches_can_be_filtered_by_product_type(client: TestClient, make_user, login_headers) -> None:
    make_user("admin-filtro@example.com", role=UserRole.ADMIN)
    setup_catalog(client, login_headers("admin-filtro@example.com"))
    make_user("filtro@example.com")
    headers = login_headers("filtro@example.com")
    client.put("/api/palate-profile", json=PROFILE, headers=headers)

    response = client.get("/api/palate-profile/matches?product_type=COFFEE", headers=headers)

    assert [item["product"]["name"] for item in response.json()] == ["Café combinando"]


def test_reported_percent_matches_rule_function(client: TestClient, make_user, login_headers) -> None:
    make_user("admin-regra@example.com", role=UserRole.ADMIN)
    setup_catalog(client, login_headers("admin-regra@example.com"))
    make_user("regra@example.com")
    headers = login_headers("regra@example.com")
    client.put("/api/palate-profile", json=PROFILE, headers=headers)

    matches = client.get("/api/palate-profile/matches", headers=headers).json()
    product = next(item["product"] for item in matches if item["product"]["name"] == "Mais próximo")
    attributes = {key: product[key] for key in ("acidity", "body", "sweetness", "intensity", "complexity")}

    expected = compute_match_percent(PROFILE, attributes)
    reported = next(item["match_percent"] for item in matches if item["product"]["name"] == "Mais próximo")
    assert reported == expected

