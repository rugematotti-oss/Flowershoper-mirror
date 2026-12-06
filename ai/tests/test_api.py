# Tests de l'API de recommandation (P3)

from fastapi.testclient import TestClient

from flowshopper_ai.api.main import app

client = TestClient(app)


# Le service répond sur /health
def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# Une route pas encore codée renvoie une erreur explicite, jamais générique
def test_unimplemented_route_is_explicit():
    response = client.get("/recommendations/for-you")
    assert response.status_code == 501
    assert response.json()["error"]["code"] == "NOT_IMPLEMENTED"
