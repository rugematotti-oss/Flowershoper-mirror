# Tests du mock : il répond au format du contrat pour chaque fonction

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# Le mock répond sur /health
def test_health():
    assert client.get("/health").json()["status"] == "ok"


# Chaque fonction renvoie une liste courte avec une raison par produit
@pytest.mark.parametrize("path", ["popular", "usual", "buy-again", "for-you", "cold-start"])
def test_each_feature_returns_items_with_reason(path):
    response = client.get(f"/recommendations/{path}", params={"villager_id": "V-0042", "k": 2})
    assert response.status_code == 200
    body = response.json()
    assert len(body["items"]) <= 2
    assert all(item["reason"] for item in body["items"])


# Les produits similaires demandent un identifiant produit valide
def test_similar_requires_product_id():
    assert client.get("/recommendations/similar").status_code == 422
    assert client.get("/recommendations/similar", params={"product_id": "FS-0001"}).status_code == 200


# Une erreur simulée est explicite
def test_simulated_error_is_explicit():
    response = client.get("/recommendations/usual", params={"villager_id": "V-0042", "simulate_error": "NOT_ENOUGH_HISTORY"})
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "NOT_ENOUGH_HISTORY"
