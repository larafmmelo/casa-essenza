from fastapi.testclient import TestClient


def subscribe(client: TestClient, headers: dict, plan: str = "WINE", frequency: str = "MONTHLY") -> dict:
    response = client.post("/api/subscriptions", json={"plan": plan, "frequency": frequency}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def charge(client: TestClient, admin_headers: dict, subscription_id: int, outcome: str, key: str):
    return client.post(
        f"/api/subscriptions/{subscription_id}/charges",
        json={"outcome": outcome},
        headers={**admin_headers, "Idempotency-Key": key},
    )


def retry(client: TestClient, admin_headers: dict, subscription_id: int, outcome: str, key: str):
    return client.post(
        f"/api/subscriptions/{subscription_id}/charges/retry",
        json={"outcome": outcome},
        headers={**admin_headers, "Idempotency-Key": key},
    )
