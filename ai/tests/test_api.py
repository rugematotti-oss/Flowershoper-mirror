
import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("CATALOG_CSV", "data/raw/flowshopper_catalog.csv")
os.environ.setdefault("USERS_CSV", "data/raw/flowshopper_users.csv")

from flowshopper_ai.api.main import app, state


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_health_lists_ready_features(client):
    response = client.get("/health")

    assert response.status_code == 200
    data = response.json()
    assert data["similar_ready"] is True
    assert data["features_ready"]["similar"] is True


def test_similar_ok_and_shape(client):
    response = client.get(
        "/recommendations/similar",
        params={"product_id": "FS-0001", "k": 3},
    )

    assert response.status_code == 200
    assert "X-Process-Time-Ms" in response.headers

    data = response.json()

    assert data["feature"] == "similar"
    assert data["model_version"]
    assert len(data["items"]) <= 3

    for item in data["items"]:
        assert item["product_id"].startswith("FS-")
        assert isinstance(item["score"], (int, float))
        assert item["reason"]


def test_similar_unknown_product_is_explicit_404(client):
    response = client.get(
        "/recommendations/similar",
        params={"product_id": "FS-9999"},
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "UNKNOWN_PRODUCT"


def test_invalid_param_is_explicit_422(client):
    response = client.get(
        "/recommendations/similar",
        params={"product_id": "FS-0001", "k": 99},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"

    invalid_mode = client.get(
        "/recommendations/similar",
        params={"product_id": "FS-0001", "mode": "magic"},
    )

    assert invalid_mode.status_code == 422
    assert invalid_mode.json()["error"]["code"] == "INVALID_REQUEST"


def test_declared_allergen_param_never_returned(client):
    response = client.get(
        "/recommendations/similar",
        params={"product_id": "FS-0001", "allergens": "gluten"},
    )

    assert response.status_code == 200

    catalog = state["similar"].c.set_index("product_id")

    for item in response.json()["items"]:
        allergens = str(
            catalog.loc[item["product_id"], "allergens"]
        ).lower().split("|")

        assert "gluten" not in allergens


def test_villager_declared_allergen_applies_via_users_csv(client):
    users = state["users"]
    matching_users = users[
        users["declared_allergens"] == "milk"
    ]

    assert not matching_users.empty

    villager_id = matching_users.index[0]

    response = client.get(
        "/recommendations/similar",
        params={
            "product_id": "FS-0002",
            "villager_id": villager_id,
        },
    )

    assert response.status_code == 200

    catalog = state["similar"].c.set_index("product_id")

    for item in response.json()["items"]:
        allergens = str(
            catalog.loc[item["product_id"], "allergens"]
        ).lower().split("|")

        assert "milk" not in allergens


@pytest.mark.parametrize(
    "path",
    [
        "/recommendations/popular",
        "/recommendations/usual?villager_id=V-0001",
        "/recommendations/buy-again?villager_id=V-0001",
        "/recommendations/for-you?villager_id=V-0001",
        "/recommendations/cold-start?villager_id=V-0001",
    ],
)
def test_unfinished_features_say_not_ready(client, path):
    response = client.get(path)

    assert response.status_code == 501
    assert response.json()["error"]["code"] == "NOT_IMPLEMENTED"


def test_reactions_stored_and_erased(client):
    body = {
        "villager_id": "V-TEST",
        "product_id": "FS-0001",
        "feature": "similar",
        "action": "dismissed",
    }

    response = client.post("/v1/reactions", json=body)

    assert response.status_code == 202
    assert any(
        item["villager_id"] == "V-TEST"
        for item in state["reactions"]
    )

    response = client.delete("/v1/villagers/V-TEST")

    assert response.status_code == 200
    assert response.json()["reactions_removed"] == 1

    assert not any(
        item["villager_id"] == "V-TEST"
        for item in state["reactions"]
    )
