# « Vos habituels » : fréquence et récence d'achat par villageois (baseline, P1)

import pandas as pd


def fit_usual(orders: pd.DataFrame, recency_weight: float = 0.0) -> pd.DataFrame:
    """Score chaque couple (villageois, produit) par fréquence, pondérée ou non par la récence."""
    raise NotImplementedError


def recommend_usual(scores: pd.DataFrame, villager_id: str, k: int = 5) -> list[str]:
    """Renvoie les k produits habituels d'un villageois."""
    raise NotImplementedError
