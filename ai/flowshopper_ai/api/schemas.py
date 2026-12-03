from typing import Literal, Optional
from pydantic import BaseModel, Field


class Item(BaseModel):
    product_id: str = Field(examples=["FS-0004"])
    name: str
    score: float
    reason: str = Field(description="Short sentence shown to the villager")


class RecoResponse(BaseModel):
    feature: Literal["popular", "usual", "buy_again", "similar", "for_you", "cold_start", "search_rerank"]
    product_id: Optional[str] = None
    villager_id: Optional[str] = None
    items: list[Item]
    count: int


class ErrorBody(BaseModel):
    code: Literal["not_ready", "product_not_found", "villager_not_found", "invalid_parameter",
                  "model_unavailable", "not_enough_history"]
    message: str
    feature: Optional[str] = None


class ErrorResponse(BaseModel):
    error: ErrorBody


class Reaction(BaseModel):
    villager_id: str = Field(examples=["V-0042"])
    product_id: str
    feature: str
    action: Literal["shown", "clicked", "added_to_cart", "dismissed"]
    simulated: bool = False
    timestamp: Optional[str] = None


class RerankRequest(BaseModel):
    villager_id: str
    query: str
    product_ids: list[str]