import os
from datetime import datetime, timezone
from typing import Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

load_dotenv()

MOCK_HOST = os.getenv("MOCK_AI_API_HOST", "0.0.0.0")
MOCK_PORT = int(os.getenv("MOCK_AI_API_PORT", "8001"))

app = FastAPI(
    title="Flowshopper Mock AI API",
    version="0.1.0-mock",
    description="Contract-shaped mock recommendations API for Web integration (port 8001).",
)


class RecommendationItem(BaseModel):
    product_id: str
    score: float = Field(..., ge=0.0, le=1.0)
    reason: str
    is_simulated: bool = False


class RecommendationResponse(BaseModel):
    user_id: str | None = None
    endpoint: str
    items: list[RecommendationItem]
    generated_at: str


class RerankRequest(BaseModel):
    query: str = Field(..., min_length=1)
    product_ids: list[str] = Field(..., min_length=1)
    user_id: str | None = None
    allergens: list[str] = Field(default_factory=list)
    diets: list[str] = Field(default_factory=list)


class RerankResponse(BaseModel):
    query: str
    ordered_product_ids: list[str]
    reasons: dict[str, str]


class ReactionEvent(BaseModel):
    user_id: str = Field(..., min_length=1)
    product_id: str = Field(..., min_length=1)
    reaction: Literal["like", "dislike", "ignore", "click", "add_to_cart"]
    source: str = "web"


def _sample_items(prefix: str, reason: str, limit: int = 5) -> list[RecommendationItem]:
    sample_ids = ["FS-0001", "FS-0012", "FS-0024", "FS-0038", "FS-0051", "FS-0067"]
    return [
        RecommendationItem(
            product_id=pid if idx == 0 else f"{prefix}-{pid}",
            score=round(max(0.1, 0.95 - idx * 0.12), 2),
            reason=reason,
        )
        for idx, pid in enumerate(sample_ids[:limit])
    ]


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "mode": "mock",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/recommendations/trending", response_model=RecommendationResponse)
def trending(
    category: str | None = None,
    limit: int = Query(default=5, ge=1, le=50),
) -> RecommendationResponse:
    reason = f"Popular across the island in {category}" if category else "Popular across the island"
    return RecommendationResponse(
        endpoint="trending",
        items=_sample_items("TRD", reason, limit),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/recommendations/usual/{user_id}", response_model=RecommendationResponse)
def usual(user_id: str, limit: int = Query(default=5, ge=1, le=50)) -> RecommendationResponse:
    return RecommendationResponse(
        user_id=user_id,
        endpoint="usual",
        items=_sample_items("USU", "In 6 of your last 10 orders", limit),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/recommendations/buy-again/{user_id}", response_model=RecommendationResponse)
def buy_again(user_id: str, limit: int = Query(default=5, ge=1, le=50)) -> RecommendationResponse:
    return RecommendationResponse(
        user_id=user_id,
        endpoint="buy_again",
        items=_sample_items("AGN", "Due for a restock based on your order cadence", limit),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/recommendations/similar/{product_id}", response_model=RecommendationResponse)
def similar(
    product_id: str,
    user_id: str | None = None,
    allergens: list[str] = Query(default=[]),
    diets: list[str] = Query(default=[]),
    limit: int = Query(default=5, ge=1, le=50),
) -> RecommendationResponse:
    constraint_note = ""
    if allergens or diets:
        constraint_note = f" (filtered for {', '.join(allergens + diets)})"
    return RecommendationResponse(
        user_id=user_id,
        endpoint="similar",
        items=_sample_items(
            "SIM",
            f"Close match to {product_id} with similar nutrition and price{constraint_note}",
            limit,
        ),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@app.get("/recommendations/for-you/{user_id}", response_model=RecommendationResponse)
def for_you(user_id: str, limit: int = Query(default=5, ge=1, le=50)) -> RecommendationResponse:
    return RecommendationResponse(
        user_id=user_id,
        endpoint="for_you",
        items=_sample_items("FYU", "Picked for you from similar shoppers and your tastes", limit),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@app.post("/search/rerank", response_model=RerankResponse)
def rerank(payload: RerankRequest) -> RerankResponse:
    ordered = list(dict.fromkeys(payload.product_ids))
    reasons = {
        pid: f"Matches '{payload.query}' and your profile"
        for pid in ordered
    }
    return RerankResponse(query=payload.query, ordered_product_ids=ordered, reasons=reasons)


@app.post("/reactions")
def record_reaction(event: ReactionEvent) -> dict[str, object]:
    return {
        "accepted": True,
        "user_id": event.user_id,
        "product_id": event.product_id,
        "reaction": event.reaction,
    }


@app.delete("/villagers/{user_id}")
def erase_villager(user_id: str) -> dict[str, object]:
    if not user_id.strip():
        raise HTTPException(status_code=400, detail="Invalid villager id")
    return {
        "erased": True,
        "user_id": user_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host=MOCK_HOST, port=MOCK_PORT, reload=True)