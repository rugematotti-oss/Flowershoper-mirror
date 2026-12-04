# Mock de l'API IA : mêmes routes que la vraie API, réponses fixes, port 8001

import asyncio
import os

from fastapi import FastAPI, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from fixtures import ERRORS, FIXTURES

app = FastAPI(title="Flowshopper AI API (mock)", version="0.1.0")

MODEL_VERSION = "mock-0.1"
VILLAGER_PATTERN = r"^V-\d{4,}$"
PRODUCT_PATTERN = r"^FS-\d{4}$"


# --- Outils communs ---

def error(code: str, status: int | None = None, message: str | None = None) -> JSONResponse:
    """Erreur explicite au format du contrat."""
    default_status, default_message = ERRORS.get(code, (400, code))
    return JSONResponse(
        status_code=status or default_status,
        content={"error": {"code": code, "message": message or default_message}},
    )


async def respond(feature: str, villager_id: str | None, k: int, simulate_error: str | None, delay_ms: int):
    """Renvoie la réponse fixe d'une fonction, ou l'erreur / le retard demandés pour tester le site."""
    if delay_ms:
        await asyncio.sleep(delay_ms / 1000)
    if simulate_error:
        return error(simulate_error)
    return {
        "feature": feature,
        "villager_id": villager_id,
        "items": FIXTURES[feature][:k],
        "model_version": MODEL_VERSION,
    }


# --- Santé ---

@app.get("/health")
def health():
    return {"status": "ok", "service": "ai-mock", "version": MODEL_VERSION}


# --- Les 5 fonctions de recommandation ---

@app.get("/recommendations/popular")
async def popular(
    villager_id: str | None = Query(None, pattern=VILLAGER_PATTERN),
    category: str | None = None,
    k: int = Query(5, ge=1, le=20),
    simulate_error: str | None = None,
    delay_ms: int = 0,
):
    return await respond("popular", villager_id, k, simulate_error, delay_ms)


@app.get("/recommendations/usual")
async def usual(
    villager_id: str = Query(..., pattern=VILLAGER_PATTERN),
    k: int = Query(5, ge=1, le=20),
    simulate_error: str | None = None,
    delay_ms: int = 0,
):
    return await respond("usual", villager_id, k, simulate_error, delay_ms)


@app.get("/recommendations/buy-again")
async def buy_again(
    villager_id: str = Query(..., pattern=VILLAGER_PATTERN),
    k: int = Query(5, ge=1, le=20),
    simulate_error: str | None = None,
    delay_ms: int = 0,
):
    return await respond("buy-again", villager_id, k, simulate_error, delay_ms)


@app.get("/recommendations/similar")
async def similar(
    product_id: str = Query(..., pattern=PRODUCT_PATTERN),
    villager_id: str | None = Query(None, pattern=VILLAGER_PATTERN),
    reason: str = Query("similar", pattern="^(similar|out_of_stock|allergen)$"),
    k: int = Query(5, ge=1, le=20),
    simulate_error: str | None = None,
    delay_ms: int = 0,
):
    return await respond("similar", villager_id, k, simulate_error, delay_ms)


@app.get("/recommendations/for-you")
async def for_you(
    villager_id: str = Query(..., pattern=VILLAGER_PATTERN),
    k: int = Query(5, ge=1, le=20),
    simulate_error: str | None = None,
    delay_ms: int = 0,
):
    return await respond("for-you", villager_id, k, simulate_error, delay_ms)


@app.get("/recommendations/cold-start")
async def cold_start(
    villager_id: str = Query(..., pattern=VILLAGER_PATTERN),
    k: int = Query(5, ge=1, le=20),
    simulate_error: str | None = None,
    delay_ms: int = 0,
):
    return await respond("cold-start", villager_id, k, simulate_error, delay_ms)


# --- Recherche : renvoie les produits dans le même ordre ---

class RerankRequest(BaseModel):
    villager_id: str
    product_ids: list[str]


@app.post("/search/rerank")
def search_rerank(body: RerankRequest):
    return {"villager_id": body.villager_id, "product_ids": body.product_ids, "model_version": MODEL_VERSION}


# --- Événements, préférences, effacement, stock : accusés de réception ---

@app.post("/events", status_code=202)
def receive_events(body: dict):
    events = body.get("events", [])
    return {"accepted": len(events), "rejected": 0}


@app.put("/villagers/{villager_id}/preferences")
def update_preferences(villager_id: str, body: dict):
    return {"villager_id": villager_id, "updated": True}


@app.delete("/villagers/{villager_id}")
def erase_villager(villager_id: str):
    return {"villager_id": villager_id, "erased": True}


@app.post("/stock")
def update_stock(body: dict):
    return {"product_id": body.get("product_id"), "updated": True}


# --- Lancement direct : python main.py ---

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("AI_MOCK_PORT", "8001")))
