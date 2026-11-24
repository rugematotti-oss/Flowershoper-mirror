# « Populaires sur l'île » : popularité globale puis par catégorie (baseline, P1)

import pandas as pd


def fit_popular(orders: pd.DataFrame, by: str = "purchases") -> pd.Series:
    """Calcule un score de popularité par produit (`purchases` ou `distinct_villagers`)."""
    raise NotImplementedError


def recommend_popular(scores: pd.Series, k: int = 5, category: str | None = None) -> list[str]:
    """Renvoie les k produits les plus populaires, éventuellement dans une catégorie."""
    raise NotImplementedError
