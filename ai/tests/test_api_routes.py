# popular et usual doivent rester servis par l'API (régression après le merge de #10)

import pytest
from fastapi.testclient import TestClient

from flowshopper_ai.api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize(
    "path, feature",
    [
        ("/recommendations/popular?k=5", "popular"),
        ("/recommendations/usual?villager_id=V-0001&k=5", "usual"),
    ],
)
def test_route_returns_items_with_reasons(client, path, feature):
    response = client.get(path)

    assert response.status_code == 200
    body = response.json()
    assert body["feature"] == feature
    assert len(body["items"]) == 5
    for item in body["items"]:
        assert item["product_id"].startswith("FS-")
        assert isinstance(item["reason"], str) and item["reason"].strip()
