"""Flowshopper recommendation API. Run: uvicorn flowshopper_ai.api.main:app --port 8000"""
import os
import time
from contextlib import asynccontextmanager
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response

from flowshopper_ai.api.schemas import ErrorResponse, Reaction, RecoResponse, RerankRequest
from flowshopper_ai.recommenders.similar import SimilarRecommender

CATALOG_CSV = os.environ.get("CATALOG_CSV", "data/raw/flowshopper_catalog.csv")
USERS_CSV = os.environ.get("USERS_CSV", "data/raw/flowshopper_users.csv")

state: dict = {"similar": None, "users": None, "reactions": []}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, feature: Optional[str] = None):
        self.status, self.code, self.message, self.feature = status, code, message, feature


def _err(status, code, message, feature=None):
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message, "feature": feature}})


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        state["similar"] = SimilarRecommender().fit(pd.read_csv(CATALOG_CSV))
    except Exception as e:  # explicit, never silent: routes answer model_unavailable
        state["similar_error"] = f"{type(e).__name__}: {e}"
    if os.path.exists(USERS_CSV):
        state["users"] = pd.read_csv(USERS_CSV).set_index("user_id")
    yield


app = FastAPI(title="Flowshopper recommendation API", version="0.1.0", lifespan=lifespan)

ERRORS = {404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}, 501: {"model": ErrorResponse},
          503: {"model": ErrorResponse}}


@app.exception_handler(ApiError)
async def api_error(_: Request, e: ApiError):
    return _err(e.status, e.code, e.message, e.feature)


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, e: RequestValidationError):
    first = e.errors()[0]
    where = ".".join(str(x) for x in first["loc"])
    return _err(422, "invalid_parameter", f"{where}: {first['msg']}")


@app.middleware("http")
async def timing(request: Request, call_next):
    t = time.perf_counter()
    resp = await call_next(request)
    resp.headers["X-Process-Time-Ms"] = f"{(time.perf_counter() - t) * 1000:.1f}"
    return resp


def _csv(v: Optional[str]) -> list[str]:
    return [x.strip() for x in v.split(",") if x.strip()] if v else []


def _declared(villager_id, allergens, diets):
    """Explicit params win. Otherwise fall back to what the villager DECLARED (users CSV). Never inferred."""
    a, d = _csv(allergens), _csv(diets)
    u = state["users"]
    if villager_id and u is not None and villager_id in u.index and not (a or d):
        row = u.loc[villager_id]
        a = _csv(row["declared_allergens"] if pd.notna(row["declared_allergens"]) else "")
        d = _csv(row["declared_diets"] if pd.notna(row["declared_diets"]) else "")
    return a, d


def _not_ready(feature, owner):
    raise ApiError(501, "not_ready", f"'{feature}' recommender is not plugged in yet ({owner}).", feature)


@app.get("/health")
def health():
    ok = state["similar"] is not None
    return {"status": "ok" if ok else "degraded", "similar_ready": ok, "error": state.get("similar_error"),
            "features_ready": {"similar": ok, "popular": False, "usual": False, "buy_again": False,
                               "for_you": False, "cold_start": False, "search_rerank": False}}


@app.get("/v1/similar/{product_id}", response_model=RecoResponse, responses=ERRORS)
def similar(product_id: str, k: int = Query(5, ge=1, le=10),
            mode: str = Query("blend", pattern="^(tfidf|numeric|blend)$"),
            villager_id: Optional[str] = None, allergens: Optional[str] = Query(None, description="comma separated"),
            diets: Optional[str] = Query(None, description="comma separated"),
            in_stock_only: bool = True):
    rec = state["similar"]
    if rec is None:
        raise ApiError(503, "model_unavailable", f"similar model not loaded: {state.get('similar_error')}", "similar")
    if product_id not in rec.idx:
        raise ApiError(404, "product_not_found", f"unknown product '{product_id}'", "similar")
    a, d = _declared(villager_id, allergens, diets)
    items = rec.recommend(product_id, k, mode, allergens=a, diets=d, in_stock_only=in_stock_only)
    return {"feature": "similar", "product_id": product_id, "villager_id": villager_id,
            "items": items, "count": len(items)}


@app.get("/v1/popular", response_model=RecoResponse, responses=ERRORS)
def popular(k: int = Query(5, ge=1, le=10), category: Optional[str] = None):
    _not_ready("popular", "P1")


@app.get("/v1/usual/{villager_id}", response_model=RecoResponse, responses=ERRORS)
def usual(villager_id: str, k: int = Query(5, ge=1, le=10)):
    _not_ready("usual", "P1")


@app.get("/v1/buy-again/{villager_id}", response_model=RecoResponse, responses=ERRORS)
def buy_again(villager_id: str, k: int = Query(5, ge=1, le=10)):
    _not_ready("buy_again", "P2")


@app.get("/v1/for-you/{villager_id}", response_model=RecoResponse, responses=ERRORS)
def for_you(villager_id: str, k: int = Query(5, ge=1, le=10), allergens: Optional[str] = None,
            diets: Optional[str] = None):
    _not_ready("for_you", "P3")


@app.get("/v1/cold-start", response_model=RecoResponse, responses=ERRORS)
def cold_start(k: int = Query(5, ge=1, le=10), allergens: Optional[str] = None, diets: Optional[str] = None,
               favorite_categories: Optional[str] = None):
    _not_ready("cold_start", "P2")


@app.post("/v1/search/rerank", response_model=RecoResponse, responses=ERRORS)
def rerank(body: RerankRequest):
    _not_ready("search_rerank", "P3")


@app.post("/v1/reactions", status_code=202)
def reactions(r: Reaction):
    state["reactions"].append(r.model_dump())
    return {"accepted": True}


@app.delete("/v1/villagers/{villager_id}", status_code=200)
def erase(villager_id: str):
    before = len(state["reactions"])
    state["reactions"] = [x for x in state["reactions"] if x["villager_id"] != villager_id]
    return {"erased": True, "reactions_removed": before - len(state["reactions"])}