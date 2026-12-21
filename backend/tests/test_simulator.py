from datetime import date


def test_quote_is_public_and_returns_breakdown(client) -> None:
    response = client.get("/api/simulator/quote?plan=WINE&frequency=SEMIANNUAL&start_date=2027-01-10")

    assert response.status_code == 200
    body = response.json()
    assert body["products_cents"] == 16900
    assert body["discount_cents"] == 1690
    assert body["shipping_cents"] == 2990
    assert body["box_total_cents"] == 18200
    assert body["boxes_per_cycle"] == 6
    assert body["cycle_total_cents"] == 109200
    assert body["next_billing_date"] == "2027-01-10"


def test_quote_defaults_start_date_to_today(client, fixed_today: date) -> None:
    response = client.get("/api/simulator/quote?plan=COFFEE&frequency=MONTHLY")

    assert response.json()["next_billing_date"] == fixed_today.isoformat()


def test_quote_rejects_unknown_plan_or_frequency(client) -> None:
    assert client.get("/api/simulator/quote?plan=CHA&frequency=MONTHLY").status_code == 422
    assert client.get("/api/simulator/quote?plan=WINE&frequency=TRIMESTRAL").status_code == 422
