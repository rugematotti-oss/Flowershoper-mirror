
"""Flowshopper recommendation API.

Run from the repository root:
    uvicorn flowshopper_ai.api.main:app --port 8000
"""

import json
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from jsonschema import Draft202012Validator, FormatChecker
from flowshopper_ai.reasons import for_you_reason
from flowshopper_ai.recommenders.for_you import (
    _collaborative_scores,
    fit_collaborative,
    recommend_for_you_detailed,
)
from flowshopper_ai.safety import filter_safe
from flowshopper_ai.api.routes import router as routes_router
from flowshopper_ai.api.schemas import (
    ErrorResponse,
    Reaction,
    RecoResponse,
    RerankRequest,
    RerankResponse,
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
ORDERS_CSV = os.environ.get(
    "ORDERS_CSV",
    "data/raw/flowshopper_orders.csv",
)

EVENTS_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "contract"
    / "events.schema.json"
)

FOR_YOU_METHOD = os.environ.get("FOR_YOU_METHOD", "item_knn")
FOR_YOU_ALPHA = float(os.environ.get("FOR_YOU_ALPHA", "0.5"))

if not 0.0 <= FOR_YOU_ALPHA <= 1.0:
    raise ValueError("FOR_YOU_ALPHA must be between 0 and 1")

state: dict = {
    "similar": None,
    "catalog": None,
    "users": None,
    "orders": None,
    "for_you_model": None,
    "for_you_model_error": None,
    "similar_error": None,
    "users_error": None,
    "for_you_reason_ready": False,
    "for_you_reason_error": None,
    "reactions": [],
    "events": [],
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
    """Load catalogue, villager data and recommendation models."""

    # Load catalogue and content-based model.
    try:
        catalog = pd.read_csv(CATALOG_CSV)
        state["catalog"] = catalog
        state["similar"] = SimilarRecommender().fit(catalog)
        state["similar_error"] = None
    except Exception as exc:
        state["catalog"] = None
        state["similar"] = None
        state["similar_error"] = f"{type(exc).__name__}: {exc}"

    # Load villager declarations.
    try:
        if os.path.exists(USERS_CSV):
            state["users"] = (
                pd.read_csv(USERS_CSV).set_index("user_id")
            )
            state["users_error"] = None
        else:
            state["users"] = None
            state["users_error"] = f"Users file not found: {USERS_CSV}"
    except Exception as exc:
        state["users"] = None
        state["users_error"] = f"{type(exc).__name__}: {exc}"

    # Train the collaborative model using the complete purchase history.
    try:
        orders = pd.read_csv(
            ORDERS_CSV,
            parse_dates=["order_date"],
        )

        state["orders"] = orders
        state["for_you_model"] = fit_collaborative(
            orders,
            method=FOR_YOU_METHOD,
        )
        state["for_you_model_error"] = None

    except Exception as exc:
        state["orders"] = None
        state["for_you_model"] = None
        state["for_you_model_error"] = (
            f"{type(exc).__name__}: {exc}"
        )

    # Check whether P1's shared explanation function is implemented.
    try:
        sample_reason = for_you_reason("sample product")

        state["for_you_reason_ready"] = (
            isinstance(sample_reason, str)
            and bool(sample_reason.strip())
        )

        state["for_you_reason_error"] = (
            None
            if state["for_you_reason_ready"]
            else "for_you_reason returned an empty explanation"
        )

    except NotImplementedError:
        state["for_you_reason_ready"] = False
        state["for_you_reason_error"] = (
            "P1's for_you_reason() is not implemented yet"
        )

    except Exception as exc:
        state["for_you_reason_ready"] = False
        state["for_you_reason_error"] = (
            f"{type(exc).__name__}: {exc}"
        )

    yield


app = FastAPI(
    title="Flowshopper Recommendation API",
    version="0.1.0",
    description="Recommendation service called by the Flowshopper web server.",
    lifespan=lifespan,
)

# popular et usual servis par routes.py, enregistrés avant les stubs
for _route in routes_router.routes:
    if _route.path in ("/recommendations/popular", "/recommendations/usual"):
        app.router.routes.append(_route)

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
    similar_ready = state["similar"] is not None

    for_you_model_ready = (
        state["for_you_model"] is not None
        and state["similar"] is not None
    )

    for_you_ready = (
        for_you_model_ready
        and state["for_you_reason_ready"]
    )

    rerank_ready = (
        state["for_you_model"] is not None
        and state["users"] is not None
        and state["catalog"] is not None
    )

    return {
        "status": "ok",
        "service": "flowshopper-ai",
        "version": app.version,
        "similar_ready": similar_ready,
        "for_you_model_ready": for_you_model_ready,
        "for_you_reason_ready": state["for_you_reason_ready"],
        "errors": {
            "similar": state["similar_error"],
            "for_you_model": state["for_you_model_error"],
            "for_you_reason": state["for_you_reason_error"],
        },
        "features_ready": {
            "similar": similar_ready,
            "popular": False,
            "usual": False,
            "buy_again": False,
            "for_you": for_you_ready,
            "cold_start": False,
            "search_rerank": rerank_ready,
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
    model = state["for_you_model"]
    catalog = state["catalog"]
    orders = state["orders"]
    users = state["users"]

    # Verify that the models and required data are available.
    if model is None or state["similar"] is None:
        raise ApiError(
            503,
            "model_unavailable",
            state["for_you_model_error"]
            or state["similar_error"]
            or "Chosen for You models are unavailable.",
            "for-you",
        )

    if catalog is None or orders is None or users is None:
        raise ApiError(
            503,
            "model_unavailable",
            "Catalogue, orders or villager data could not be loaded.",
            "for-you",
        )

    # Verify villager identity and purchase history.
    if villager_id not in users.index:
        raise ApiError(
            404,
            "villager_not_found",
            f"Unknown villager '{villager_id}'.",
            "for-you",
        )

    if villager_id not in model.user_index:
        raise ApiError(
            422,
            "not_enough_history",
            "No purchase history is available for this villager.",
            "for-you",
        )

    # Do not return recommendations with fabricated explanations.
    if not state["for_you_reason_ready"]:
        raise ApiError(
            501,
            "not_ready",
            "Chosen for You requires P1's unfinished "
            "for_you_reason() implementation.",
            "for-you",
        )

    # Calculate collaborative and content-based scores.
    recommendations = recommend_for_you_detailed(
        collab_model=model,
        content_model=state["similar"],
        villager_id=villager_id,
        k=k,
        alpha=FOR_YOU_ALPHA,
    )

    declared_allergens, declared_diets = _declared(
        villager_id,
        None,
        None,
    )

    # Apply P1's shared allergen and diet filter.
    recommended_ids = [
        item["product_id"] for item in recommendations
    ]

    safe_ids = set(
        filter_safe(
            recommended_ids,
            catalog,
            declared_allergens,
            declared_diets,
        )
    )

    # Apply live catalogue stock information.
    stock = pd.to_numeric(
        catalog["stock"],
        errors="coerce",
    ).fillna(0)

    in_stock_ids = set(
        catalog.loc[stock > 0, "id"]
    )

    recommendations = [
        item
        for item in recommendations
        if item["product_id"] in safe_ids
        and item["product_id"] in in_stock_ids
    ]

    # An empty recommendation list is a valid response.
    if not recommendations:
        return {
            "feature": "for-you",
            "villager_id": villager_id,
            "items": [],
            "model_version": app.version,
        }

    # Identify the villager's latest purchased product as the
    # explanation anchor expected by P1's shared reason function.
    villager_orders = orders[
        orders["user_id"] == villager_id
    ]

    latest_order_number = villager_orders["order_number"].max()

    latest_order = villager_orders[
        villager_orders["order_number"] == latest_order_number
    ].sort_values("product_id")

    anchor_product_id = latest_order.iloc[-1]["product_id"]

    catalog_by_id = catalog.set_index("id", drop=False)
    anchor_product_name = str(
        catalog_by_id.loc[anchor_product_id, "name"]
    )

    # Use P1's shared explanation function.
    try:
        reason = for_you_reason(anchor_product_name)
    except NotImplementedError:
        raise ApiError(
            501,
            "not_ready",
            "P1's for_you_reason() is not implemented yet.",
            "for-you",
        )

    if not isinstance(reason, str) or not reason.strip():
        raise ApiError(
            503,
            "model_unavailable",
            "The shared explanation function returned no explanation.",
            "for-you",
        )

    items = [
        {
            "product_id": item["product_id"],
            "score": item["score"],
            "reason": reason,
        }
        for item in recommendations
    ]

    return {
        "feature": "for-you",
        "villager_id": villager_id,
        "items": items,
        "model_version": app.version,
    }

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


@app.post(
    "/search/rerank",
    response_model=RerankResponse,
    responses=ERRORS,
)
def rerank(body: RerankRequest):
    """Rerank only the supplied search candidates."""
    model = state["for_you_model"]
    users = state["users"]
    catalog = state["catalog"]

    if model is None or users is None or catalog is None:
        raise ApiError(
            503,
            "model_unavailable",
            "The collaborative model or required data is unavailable.",
            "search-rerank",
        )

    if body.villager_id not in users.index:
        raise ApiError(
            404,
            "villager_not_found",
            f"Unknown villager: {body.villager_id}",
            "search-rerank",
        )

    if not body.product_ids:
        raise ApiError(
            422,
            "invalid_parameter",
            "product_ids must contain at least one product.",
            "search-rerank",
        )

    import re

    for product_id in body.product_ids:
        if not isinstance(product_id, str) or not re.fullmatch(
            r"FS-\d{4}", product_id
        ):
            raise ApiError(
                422,
                "invalid_parameter",
                f"Invalid product ID: {product_id}",
                "search-rerank",
            )

    catalog_ids = set(catalog["id"].astype(str))

    for product_id in body.product_ids:
        if product_id not in catalog_ids:
            raise ApiError(
                404,
                "product_not_found",
                f"Unknown product: {product_id}",
                "search-rerank",
            )

    scores = _collaborative_scores(model, body.villager_id)
    score_by_product = {
        str(product_id): float(score)
        for product_id, score in zip(model.product_ids, scores)
    }

    # Stable sorting preserves the original candidate order on ties.
    ranked = sorted(
        enumerate(body.product_ids),
        key=lambda pair: (
            -score_by_product.get(pair[1], 0.0),
            pair[0],
        ),
    )

    return {
        "villager_id": body.villager_id,
        "product_ids": [product_id for _, product_id in ranked],
        "model_version": app.version,
    }


@app.post("/events", status_code=202)
def events(body: dict):
    """Validate and store valid events from a batch."""
    try:
        schema = json.loads(
            EVENTS_SCHEMA_PATH.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as exc:
        raise ApiError(
            503,
            "model_unavailable",
            f"Cannot load event schema: {exc}",
        )

    # Validate batch structure independently from individual events.
    batch_schema = {
        **schema,
        "properties": {
            **schema["properties"],
            "events": {
                **schema["properties"]["events"],
                "items": {},
            },
        },
    }

    batch_validator = Draft202012Validator(
        batch_schema,
        format_checker=FormatChecker(),
    )

    batch_errors = list(batch_validator.iter_errors(body))

    if batch_errors:
        error = batch_errors[0]
        raise ApiError(
            422,
            "invalid_parameter",
            f"Invalid event batch: {error.message}",
        )

    event_validator = Draft202012Validator(
        schema,
        format_checker=FormatChecker(),
    )

    accepted = 0
    rejected = 0

    for event in body["events"]:
        errors = list(
            event_validator.iter_errors({"events": [event]})
        )

        if errors:
            rejected += 1
        else:
            state["events"].append(event)
            accepted += 1

    return {
        "accepted": accepted,
        "rejected": rejected,
    }


# Retained for compatibility with the existing API.
@app.post("/v1/reactions", status_code=202)
def reactions(reaction: Reaction):
    state["reactions"].append(reaction.model_dump())
    return {"accepted": True}


@app.delete("/villagers/{villager_id}")
@app.delete("/v1/villagers/{villager_id}", include_in_schema=False)
def erase(villager_id: str):
    """Remove in-memory events and reactions for a villager.

    Source order history and derived models are not erased or retrained.
    Full erasure requires coordination with the Web server and data owner.
    """
    reactions_before = len(state["reactions"])
    events_before = len(state["events"])

    state["reactions"] = [
        item for item in state["reactions"]
        if item["villager_id"] != villager_id
    ]

    state["events"] = [
        item for item in state["events"]
        if item["villager_id"] != villager_id
    ]

    return {
        "erased": True,
        "reactions_removed": reactions_before - len(state["reactions"]),
        "events_removed": events_before - len(state["events"]),
    }
