
"""Flowshopper recommendation API.

Run from the repository root:
    uvicorn flowshopper_ai.api.main:app --port 8000
"""

import os
import time
from contextlib import asynccontextmanager
from typing import Optional

import pandas as pd
from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from flowshopper_ai.api.schemas import (
    ErrorResponse,
    Reaction,
    RecoResponse,
    RerankRequest,
)
from flowshopper_ai.recommenders.similar import SimilarRecommender


CATALOG_CSV = os.environ.get(
    "CATALOG_CSV",
    "data/raw/flowshopper_catalog.csv",
)
USERS_CSV = os.environ.get(
    "USERS_CSV",
    "data/raw/flowshopper_users.csv",
)

state: dict = {
    "similar": None,
    "users": None,
    "reactions": [],
    "similar_error": None,
    "users_error": None,
}


class ApiError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        message: str,
        feature: Optional[str] = None,
    ):
        self.status = status
        self.code = code
        self.message = message
        self.feature = feature


def _err(status, code, message, feature=None):
    """Return an error using the shared OpenAPI error vocabulary."""
    code_mapping = {
        "not_ready": "NOT_IMPLEMENTED",
        "product_not_found": "UNKNOWN_PRODUCT",
        "villager_not_found": "UNKNOWN_VILLAGER",
        "invalid_parameter": "INVALID_REQUEST",
        "model_unavailable": "MODEL_NOT_LOADED",
        "not_enough_history": "NOT_ENOUGH_HISTORY",
    }

    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code_mapping.get(code, code),
                "message": message,
            }
        },
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load API dependencies and keep explicit startup errors."""
    try:
        catalog = pd.read_csv(CATALOG_CSV)
        state["similar"] = SimilarRecommender().fit(catalog)
        state["catalog"] = catalog
        state["similar_error"] = None
    except Exception as exc:
        state["similar"] = None
        state["catalog"] = None
        state["similar_error"] = f"{type(exc).__name__}: {exc}"

    try:
        if os.path.exists(USERS_CSV):
            state["users"] = pd.read_csv(USERS_CSV).set_index("user_id")
        else:
            state["users"] = None
            state["users_error"] = f"Users file not found: {USERS_CSV}"
    except Exception as exc:
        state["users"] = None
        state["users_error"] = f"{type(exc).__name__}: {exc}"

    yield


app = FastAPI(
    title="Flowshopper Recommendation API",
    version="0.1.0",
    description="Recommendation service called by the Flowshopper web server.",
    lifespan=lifespan,
)

ERRORS = {
    404: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
    501: {"model": ErrorResponse},
    503: {"model": ErrorResponse},
}


@app.exception_handler(ApiError)
async def api_error(_: Request, exc: ApiError):
    return _err(
        exc.status,
        exc.code,
        exc.message,
        exc.feature,
    )


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    first = exc.errors()[0]
    location = ".".join(str(part) for part in first["loc"])

    return _err(
        422,
        "invalid_parameter",
        f"{location}: {first['msg']}",
    )


@app.middleware("http")
async def timing(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)

    response.headers["X-Process-Time-Ms"] = (
        f"{(time.perf_counter() - started) * 1000:.1f}"
    )

    return response


def _csv(value) -> list[str]:
    """Parse comma- or pipe-separated declared values."""
    if value is None:
        return []

    if isinstance(value, (list, tuple, set)):
        return [
            str(item).strip().lower()
            for item in value
            if str(item).strip()
        ]

    normalized = str(value).replace("|", ",")

    return [
        item.strip().lower()
        for item in normalized.split(",")
        if item.strip()
    ]


def _declared(villager_id, allergens, diets):
    """Use explicit declarations first, otherwise the users CSV."""
    declared_allergens = _csv(allergens)
    declared_diets = _csv(diets)

    users = state["users"]

    if (
        villager_id
        and users is not None
        and villager_id in users.index
        and not (declared_allergens or declared_diets)
    ):
        row = users.loc[villager_id]

        declared_allergens = _csv(row.get("declared_allergens"))
        declared_diets = _csv(row.get("declared_diets"))

    return declared_allergens, declared_diets


def _not_ready(feature, owner):
    raise ApiError(
        501,
        "not_ready",
        f"'{feature}' is not implemented yet (owner: {owner}).",
        feature,
    )


@app.get("/health")
def health():
    """Report service availability and individual feature readiness."""
    similar_ready = state["similar"] is not None

    return {
        "status": "ok",
        "service": "flowshopper-ai",
        "version": app.version,
        "similar_ready": similar_ready,
        "error": state.get("similar_error"),
        "features_ready": {
            "similar": similar_ready,
            "popular": False,
            "usual": False,
            "buy_again": False,
            "for_you": False,
            "cold_start": False,
            "search_rerank": False,
        },
    }


@app.get(
    "/recommendations/similar",
    response_model=RecoResponse,
    responses=ERRORS,
)
def similar(
    product_id: str = Query(..., pattern=r"^FS-\d{4}$"),
    villager_id: Optional[str] = Query(
        None,
        pattern=r"^V-\d{4,}$",
    ),
    reason: str = Query(
        "similar",
        pattern=r"^(similar|out_of_stock|allergen)$",
    ),
    k: int = Query(5, ge=1, le=20),
    mode: str = Query(
        "blend",
        pattern=r"^(tfidf|numeric|blend)$",
    ),
    allergens: Optional[str] = Query(
        None,
        description="Optional comma- or pipe-separated allergen declarations",
    ),
    diets: Optional[str] = Query(
        None,
        description="Optional comma- or pipe-separated diet declarations",
    ),
    in_stock_only: bool = True,
):

    recommender = state["similar"]

    if recommender is None:
        raise ApiError(
            503,
            "model_unavailable",
            f"Similar model could not be loaded: {state.get('similar_error')}",
            "similar",
        )

    if product_id not in recommender.idx:
        raise ApiError(
            404,
            "product_not_found",
            f"Unknown product '{product_id}'.",
            "similar",
        )

    declared_allergens, declared_diets = _declared(
        villager_id,
        allergens,
        diets,
    )

    if reason != "similar":
        _not_ready(
            f"similar replacement mode '{reason}'",
            "P3",
        )

    # Candidates remain in stock when suggesting replacements.
    items = recommender.recommend(
        product_id,
        k=k,
        mode=mode,
        allergens=declared_allergens,
        diets=declared_diets,
        in_stock_only=in_stock_only,
    )

    return {
        "feature": "similar",
        "villager_id": villager_id,
        "items": items,
        "model_version": app.version,
    }


@app.get(
    "/recommendations/popular",
    response_model=RecoResponse,
    responses=ERRORS,
)
def popular(
    villager_id: Optional[str] = Query(
        None,
        pattern=r"^V-\d{4,}$",
    ),
    category: Optional[str] = None,
    k: int = Query(5, ge=1, le=20),
):
    _not_ready("popular", "P1")


@app.get(
    "/recommendations/usual",
    response_model=RecoResponse,
    responses=ERRORS,
)
def usual(
    villager_id: str = Query(..., pattern=r"^V-\d{4,}$"),
    k: int = Query(5, ge=1, le=20),
):
    _not_ready("usual", "P1")


@app.get(
    "/recommendations/buy-again",
    response_model=RecoResponse,
    responses=ERRORS,
)
def buy_again(
    villager_id: str = Query(..., pattern=r"^V-\d{4,}$"),
    k: int = Query(5, ge=1, le=20),
):
    _not_ready("buy-again", "P2")


@app.get(
    "/recommendations/for-you",
    response_model=RecoResponse,
    responses=ERRORS,
)
def for_you(
    villager_id: str = Query(..., pattern=r"^V-\d{4,}$"),
    k: int = Query(5, ge=1, le=20),
):
    _not_ready("for-you", "P3: shared explanation dependency pending")


@app.get(
    "/recommendations/cold-start",
    response_model=RecoResponse,
    responses=ERRORS,
)
def cold_start(
    villager_id: str = Query(..., pattern=r"^V-\d{4,}$"),
    k: int = Query(5, ge=1, le=20),
):
    _not_ready("cold-start", "P2")


@app.post("/search/rerank", responses=ERRORS)
def rerank(body: RerankRequest):
    _not_ready("search-rerank", "P3")


# Temporary compatibility route. The contract's POST /events batch
# endpoint will replace this when its event schema is integrated.
@app.post("/v1/reactions", status_code=202)
def reactions(reaction: Reaction):
    state["reactions"].append(reaction.model_dump())
    return {"accepted": True}


@app.delete("/villagers/{villager_id}")
@app.delete("/v1/villagers/{villager_id}", include_in_schema=False)
def erase(villager_id: str):
    """Remove stored reaction records for this villager.

    This does not yet erase source order history or retrain derived models.
    Those operations must be coordinated with the Web server and data owner.
    """
    before = len(state["reactions"])

    state["reactions"] = [
        item
        for item in state["reactions"]
        if item["villager_id"] != villager_id
    ]

    return {
        "erased": True,
        "reactions_removed": before - len(state["reactions"]),
    }
