from fastapi import APIRouter, Query
from fastapi.responses import JSONResponse

from flowshopper_ai.config import DATA_DIR, MODELS_DIR, DEFAULT_K
from flowshopper_ai.data import load_catalog, load_orders, load_users
from flowshopper_ai.recommenders import popular as pop_mod
from flowshopper_ai.recommenders import usual as usual_mod
from flowshopper_ai.recommenders import buy_again as ba_mod
from flowshopper_ai.recommenders import cold_start as cs_mod
from flowshopper_ai.recommenders import similar as sim_mod
from flowshopper_ai import __version__

router = APIRouter()


# --- Données et modèles chargés une seule fois au démarrage ---

_catalog = None
_orders = None
_users = None
_popular_scores = None
_usual_scores = None
_buy_again_bundle = None
_similarity_model = None


def _load():
    global _catalog, _orders, _users, _popular_scores, _usual_scores, _buy_again_bundle, _similarity_model
    if _catalog is not None:
        return
    _catalog = load_catalog(DATA_DIR)
    _orders = load_orders(DATA_DIR)
    _users = load_users(DATA_DIR)
    _popular_scores = pop_mod.fit_popular(_orders, by=pop_mod.DISTINCT_VILLAGERS)
    _usual_scores = usual_mod.fit_usual(_orders)
    try:
        _buy_again_bundle = ba_mod.load_buy_again_model(MODELS_DIR / ba_mod.MODEL_FILENAME)
    except FileNotFoundError:
        _buy_again_bundle = None
    try:
        _similarity_model = sim_mod.fit_similarity(_catalog)
    except Exception:
        _similarity_model = None


def _villager_prefs(villager_id: str) -> dict:
    if _users is None:
        return {}
    row = _users[_users["user_id"] == villager_id]
    if row.empty:
        return {}
    r = row.iloc[0]
    return {
        "declared_allergens": r["declared_allergens"],
        "declared_diets": r["declared_diets"],
        "favorite_categories": r["favorite_categories"],
    }


def not_implemented(feature: str) -> JSONResponse:
    return JSONResponse(
        status_code=501,
        content={"error": {"code": "NOT_IMPLEMENTED", "message": f"{feature} n'est pas encore disponible"}},
    )


def _resp(feature: str, villager_id: str | None, items: list[dict]) -> dict:
    return {
        "feature": feature,
        "villager_id": villager_id,
        "items": items,
        "model_version": __version__,
    }


# --- Les 5 fonctions de recommandation ---

@router.get("/recommendations/popular")
def popular(
    villager_id: str = Query(default=""),
    category: str = Query(default=""),
    k: int = Query(default=DEFAULT_K, ge=1, le=20),
):
    _load()
    prefs = _villager_prefs(villager_id) if villager_id else {}
    items = pop_mod.recommend_popular_with_reasons(
        _popular_scores,
        by=pop_mod.DISTINCT_VILLAGERS,
        k=k,
        category=category or None,
        catalog=_catalog,
        declared_allergens=prefs.get("declared_allergens", []),
        declared_diets=prefs.get("declared_diets", []),
    )
    return _resp("popular", villager_id or None, items)


@router.get("/recommendations/usual")
def usual(
    villager_id: str = Query(...),
    k: int = Query(default=DEFAULT_K, ge=1, le=20),
):
    _load()
    prefs = _villager_prefs(villager_id)
    if villager_id not in _usual_scores.index:
        return JSONResponse(status_code=409, content={"error": {"code": "NOT_ENOUGH_HISTORY", "message": "Pas assez de commandes"}})
    items = usual_mod.recommend_usual_with_reasons(
        _usual_scores,
        villager_id,
        k=k,
        catalog=_catalog,
        declared_allergens=prefs.get("declared_allergens", []),
        declared_diets=prefs.get("declared_diets", []),
    )
    if not items:
        return JSONResponse(status_code=409, content={"error": {"code": "NOT_ENOUGH_HISTORY", "message": "Pas assez de commandes"}})
    return _resp("usual", villager_id, items)


@router.get("/recommendations/buy-again")
def buy_again(
    villager_id: str = Query(...),
    k: int = Query(default=DEFAULT_K, ge=1, le=20),
):
    _load()
    if _buy_again_bundle is None:
        return not_implemented("buy-again")
    history = _orders[_orders["user_id"] == villager_id]
    if history.empty:
        return JSONResponse(status_code=409, content={"error": {"code": "NOT_ENOUGH_HISTORY", "message": "Pas assez de commandes"}})
    features = ba_mod.build_features(history, with_labels=False)
    bundle = _buy_again_bundle
    product_ids = ba_mod.recommend_buy_again(bundle["model"], features, villager_id, k=k, threshold=bundle["threshold"])
    items = [{"product_id": pid, "score": 1.0, "reason": "Dans vos commandes habituelles"} for pid in product_ids]
    return _resp("buy-again", villager_id, items)


@router.get("/recommendations/similar")
def similar(
    product_id: str = Query(...),
    villager_id: str = Query(default=""),
    reason: str = Query(default="similar"),
    k: int = Query(default=DEFAULT_K, ge=1, le=20),
):
    _load()
    if _similarity_model is None:
        return not_implemented("similar")
    prefs = _villager_prefs(villager_id) if villager_id else {}
    product_ids = sim_mod.recommend_similar(_similarity_model, product_id, k=k + 5)
    from flowshopper_ai.safety import filter_safe
    product_ids = filter_safe(
        product_ids,
        _catalog,
        declared_allergens=prefs.get("declared_allergens", []),
        declared_diets=prefs.get("declared_diets", []),
    )[:k]
    items = [
        {"product_id": pid, "score": 1.0, "reason": sim_mod.similar_reason(product_id, pid, _catalog)}
        for pid in product_ids
    ]
    return _resp("similar", villager_id or None, items)


@router.get("/recommendations/for-you")
def for_you():
    return not_implemented("for-you")


@router.get("/recommendations/cold-start")
def cold_start(
    villager_id: str = Query(...),
    k: int = Query(default=DEFAULT_K, ge=1, le=20),
):
    _load()
    prefs = _villager_prefs(villager_id)
    product_ids = cs_mod.recommend_cold_start(prefs, _catalog, _popular_scores, k=k)
    from flowshopper_ai.reasons import cold_start_reason
    items = [
        {"product_id": pid, "score": 1.0, "reason": cold_start_reason(prefs.get("favorite_categories", [None])[0] if prefs.get("favorite_categories") else None)}
        for pid in product_ids
    ]
    return _resp("cold-start", villager_id, items)


# --- Recherche, événements, villageois et stock ---

@router.post("/search/rerank")
def search_rerank():
    return not_implemented("search-rerank")


@router.post("/events")
def receive_events():
    return JSONResponse(status_code=204, content=None)


@router.put("/villagers/{villager_id}/preferences")
def update_preferences(villager_id: str):
    return JSONResponse(status_code=204, content=None)


@router.delete("/villagers/{villager_id}")
def erase_villager(villager_id: str):
    return JSONResponse(status_code=204, content=None)


@router.post("/stock")
def update_stock():
    return JSONResponse(status_code=204, content=None)
