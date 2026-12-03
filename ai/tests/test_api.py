import os
import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("CATALOG_CSV", "data/raw/flowshopper_catalog.csv")
os.environ.setdefault("USERS_CSV", "data/raw/flowshopper_users.csv")
from flowshopper_ai.api.main import app, state


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_lists_ready_features(client):
    j = client.get("/health").json()
    assert j["similar_ready"] and j["features_ready"]["similar"] is True


def test_similar_ok_and_shape(client):
    r = client.get("/v1/similar/FS-0001?k=3")
    assert r.status_code == 200 and "X-Process-Time-Ms" in r.headers
    j = r.json()
    assert j["feature"] == "similar" and j["count"] == len(j["items"]) <= 3
    assert all(i["reason"] for i in j["items"])


def test_similar_unknown_product_is_explicit_404(client):
    r = client.get("/v1/similar/FS-9999")
    assert r.status_code == 404 and r.json()["error"]["code"] == "product_not_found"


def test_invalid_param_is_explicit_422(client):
    r = client.get("/v1/similar/FS-0001?k=99")
    assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_parameter"
    assert client.get("/v1/similar/FS-0001?mode=magic").json()["error"]["code"] == "invalid_parameter"


def test_declared_allergen_param_never_returned(client):
    c = state["similar"].c.set_index("product_id")
    for r in client.get("/v1/similar/FS-0001?allergens=gluten").json()["items"]:
        assert "gluten" not in str(c.allergens[r["product_id"]]).split("|")


def test_villager_declared_allergen_applies_via_users_csv(client):
    u = state["users"]
    vid = u[u.declared_allergens == "milk"].index[0]
    c = state["similar"].c.set_index("product_id")
    for r in client.get(f"/v1/similar/FS-0002?villager_id={vid}").json()["items"]:
        assert "milk" not in str(c.allergens[r["product_id"]]).split("|")


@pytest.mark.parametrize("path", ["/v1/popular", "/v1/usual/V-0001", "/v1/buy-again/V-0001",
                                  "/v1/for-you/V-0001", "/v1/cold-start"])
def test_unfinished_features_say_not_ready(client, path):
    r = client.get(path)
    assert r.status_code == 501 and r.json()["error"]["code"] == "not_ready"


def test_reactions_stored_and_erased(client):
    body = {"villager_id": "V-TEST", "product_id": "FS-0001", "feature": "similar", "action": "dismissed"}
    assert client.post("/v1/reactions", json=body).status_code == 202
    assert any(x["villager_id"] == "V-TEST" for x in state["reactions"])
    assert client.delete("/v1/villagers/V-TEST").json()["reactions_removed"] == 1
    assert not any(x["villager_id"] == "V-TEST" for x in state["reactions"])