# « Choisi pour vous » : hybride filtrage collaboratif + contenu (P3)

import pandas as pd


def fit_collaborative(orders: pd.DataFrame, method: str = "item_knn"):
    """Entraîne la partie collaborative (kNN par produit ou TruncatedSVD)."""
    raise NotImplementedError


def recommend_for_you(collab_model, content_model, villager_id: str, k: int = 5, alpha: float = 0.5) -> list[str]:
    """Combine les deux scores et renvoie k produits jamais achetés par le villageois."""
    raise NotImplementedError
