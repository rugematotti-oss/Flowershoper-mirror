# Routes prévues par le contrat : elles répondent 501 tant qu'elles ne sont pas codées

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter()


# Réponse explicite pour une route pas encore implémentée
def not_implemented(feature: str) -> JSONResponse:
    return JSONResponse(
        status_code=501,
        content={"error": {"code": "NOT_IMPLEMENTED", "message": f"{feature} n'est pas encore disponible"}},
    )


# --- Les 5 fonctions de recommandation ---

@router.get("/recommendations/popular")
def popular():
    return not_implemented("popular")


@router.get("/recommendations/usual")
def usual():
    return not_implemented("usual")


@router.get("/recommendations/buy-again")
def buy_again():
    return not_implemented("buy-again")


@router.get("/recommendations/similar")
def similar():
    return not_implemented("similar")


@router.get("/recommendations/for-you")
def for_you():
    return not_implemented("for-you")


@router.get("/recommendations/cold-start")
def cold_start():
    return not_implemented("cold-start")


# --- Recherche, événements, villageois et stock ---

@router.post("/search/rerank")
def search_rerank():
    return not_implemented("search-rerank")


@router.post("/events")
def receive_events():
    return not_implemented("events")


@router.put("/villagers/{villager_id}/preferences")
def update_preferences(villager_id: str):
    return not_implemented("preferences")


@router.delete("/villagers/{villager_id}")
def erase_villager(villager_id: str):
    return not_implemented("erase")


@router.post("/stock")
def update_stock():
    return not_implemented("stock")
