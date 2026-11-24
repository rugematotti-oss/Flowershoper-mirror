# Schémas Pydantic des requêtes et réponses, alignés sur contract/openapi.yaml

from pydantic import BaseModel, Field


# Un produit recommandé avec sa raison
class RecommendationItem(BaseModel):
    product_id: str = Field(pattern=r"^FS-\d{4}$")
    score: float
    reason: str


# Réponse commune à toutes les fonctions
class RecommendationResponse(BaseModel):
    feature: str
    villager_id: str | None = None
    items: list[RecommendationItem]
    model_version: str


# Erreur explicite avec sa raison
class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


# Préférences déclarées par le villageois
class Preferences(BaseModel):
    diets: list[str] = []
    allergens: list[str] = []
    favorite_categories: list[str] = []


# Réordonnancement des résultats de recherche
class RerankRequest(BaseModel):
    villager_id: str
    product_ids: list[str]


class RerankResponse(BaseModel):
    villager_id: str
    product_ids: list[str]
