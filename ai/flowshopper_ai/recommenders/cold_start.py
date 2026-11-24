# Nouveau villageois : popularité, préférences déclarées puis bascule selon l'historique (P2)

import pandas as pd


def recommend_cold_start(
    preferences: dict,
    catalog: pd.DataFrame,
    popular_scores: pd.Series,
    k: int = 5,
) -> list[str]:
    """Recommande à partir des seules préférences déclarées (régimes, allergies, catégories)."""
    raise NotImplementedError


def choose_strategy(n_orders: int) -> str:
    """Choisit l'approche à utiliser selon le nombre de commandes du villageois."""
    raise NotImplementedError
