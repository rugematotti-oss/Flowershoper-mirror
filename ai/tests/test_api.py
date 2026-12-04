
import os

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("CATALOG_CSV", "data/raw/flowshopper_catalog.csv")
os.environ.setdefault("USERS_CSV", "data/raw/flowshopper_users.csv")
os.environ.setdefault("ORDERS_CSV","data/raw/flowshopper_orders.csv")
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

def test_for_you_collaborative_model_is_loaded(client):
    model = state["for_you_model"]

    assert model is not None, state["for_you_model_error"]
    assert model.method == "item_knn"
    assert model.matrix.shape[0] == len(model.user_ids)


def test_for_you_endpoint_reports_explanation_dependency(client):
    model = state["for_you_model"]
    assert model is not None

    villager_id = model.user_ids[0]

    response = client.get(
        "/recommendations/for-you",
        params={"villager_id": villager_id, "k": 5},
    )

    if state["for_you_reason_ready"]:
        assert response.status_code == 200
        assert response.json()["feature"] == "for-you"
        assert response.json()["model_version"]
    else:
        assert response.status_code == 501
        assert response.json()["error"]["code"] == "NOT_IMPLEMENTED"
        assert "for_you_reason" in response.json()["error"]["message"]
def test_search_rerank_preserves_candidates_and_sorts_by_score(client):
    from flowshopper_ai.recommenders.for_you import _collaborative_scores

    model = state["for_you_model"]
    villager_id = next(
        user_id for user_id in model.user_ids
        if user_id in state["users"].index
    )

    candidates = list(model.product_ids[:10])
    scores = _collaborative_scores(model, villager_id)
    score_map = dict(zip(model.product_ids, scores))

    expected = sorted(
        enumerate(candidates),
        key=lambda pair: (-float(score_map[pair[1]]), pair[0]),
    )
    expected_ids = [product_id for _, product_id in expected]

    response = client.post(
        "/search/rerank",
        json={
            "villager_id": villager_id,
            "product_ids": candidates,
        },
    )

    assert response.status_code == 200, response.text
    data = response.json()
    assert data["product_ids"] == expected_ids
    assert sorted(data["product_ids"]) == sorted(candidates)
    assert data["model_version"]


def test_search_rerank_rejects_unknown_villager(client):
    response = client.post(
        "/search/rerank",
        json={
            "villager_id": "V-999999",
            "product_ids": ["FS-0001"],
        },
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "UNKNOWN_VILLAGER"


def test_search_rerank_rejects_unknown_product(client):
    villager_id = state["for_you_model"].user_ids[0]

    response = client.post(
        "/search/rerank",
        json={
            "villager_id": villager_id,
            "product_ids": ["FS-9999"],
        },
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "UNKNOWN_PRODUCT"


def test_search_rerank_rejects_invalid_product_id(client):
    villager_id = state["for_you_model"].user_ids[0]

    response = client.post(
        "/search/rerank",
        json={
            "villager_id": villager_id,
            "product_ids": ["INVALID"],
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_events_accept_valid_and_reject_invalid_individually(client):
    valid_event = {
        "event_id": "123e4567-e89b-12d3-a456-426614174000",
        "name": "product_viewed",
        "villager_id": "V-0001",
        "session_id": "session-test",
        "occurred_at": "2026-12-04T12:00:00Z",
        "consent": "personalization",
        "simulated": False,
        "payload": {"product_id": "FS-0001"},
    }

    invalid_event = {
        **valid_event,
        "event_id": "not-a-uuid",
    }

    response = client.post(
        "/events",
        json={"events": [valid_event, invalid_event]},
    )

    assert response.status_code == 202, response.text
    assert response.json() == {"accepted": 1, "rejected": 1}
    assert valid_event in state["events"]


def test_events_rejects_invalid_batch_structure(client):
    response = client.post("/events", json={"events": []})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_villager_deletion_removes_events_and_reactions(client):
    villager_id = "V-TEST-DELETE"

    state["reactions"].append({
        "villager_id": villager_id,
        "product_id": "FS-0001",
        "feature": "similar",
        "action": "dismissed",
        "simulated": False,
        "timestamp": None,
    })

    state["events"].append({
        "event_id": "123e4567-e89b-12d3-a456-426614174001",
        "name": "feature_used",
        "villager_id": villager_id,
        "session_id": "delete-test",
        "occurred_at": "2026-12-04T12:00:00Z",
        "consent": "analytics",
        "simulated": False,
        "payload": {"feature_name": "similar"},
    })

    response = client.delete(f"/villagers/{villager_id}")

    assert response.status_code == 200
    assert response.json()["reactions_removed"] == 1
    assert response.json()["events_removed"] == 1

    assert not any(
        item["villager_id"] == villager_id
        for item in state["reactions"]
    )
    assert not any(
        item["villager_id"] == villager_id
        for item in state["events"]
    )
