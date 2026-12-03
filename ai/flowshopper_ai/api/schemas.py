from typing import Literal, Optional

from pydantic import BaseModel, Field


Feature = Literal[
    "popular",
    "usual",
    "buy-again",
    "similar",
    "for-you",
    "cold-start",
]


class Item(BaseModel):
    product_id: str = Field(pattern=r"^FS-\d{4}$")
    score: float
    reason: str


class RecoResponse(BaseModel):
    feature: Feature
    villager_id: Optional[str] = None
    items: list[Item] = Field(max_length=20)
    model_version: str


class ErrorBody(BaseModel):
    code: Literal[
        "INVALID_REQUEST",
        "UNKNOWN_VILLAGER",
        "UNKNOWN_PRODUCT",
        "NOT_ENOUGH_HISTORY",
        "MODEL_NOT_LOADED",
        "NOT_IMPLEMENTED",
    ]
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody


# Retained temporarily for the existing reactions route.
# We will replace this with the contract's event-batch model in a later step.
class Reaction(BaseModel):
    villager_id: str
    product_id: str
    feature: str
    action: Literal[
        "shown",
        "clicked",
        "added_to_cart",
        "dismissed",
    ]
    simulated: bool = False
    timestamp: Optional[str] = None


class RerankRequest(BaseModel):
    villager_id: str = Field(pattern=r"^V-\d{4,}$")
    product_ids: list[str]


class RerankResponse(BaseModel):
    villager_id: str
    product_ids: list[str]
    model_version: str