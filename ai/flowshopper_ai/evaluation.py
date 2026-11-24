# Protocole d'évaluation commun à toutes les fonctions : Precision@k, Recall@k, NDCG@k (P2)

from collections.abc import Callable

import pandas as pd


# --- Métriques de classement ---

def precision_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    """Part des k premiers produits recommandés qui sont réellement achetés."""
    raise NotImplementedError


def recall_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    """Part des produits réellement achetés retrouvés dans les k premiers."""
    raise NotImplementedError


def ndcg_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    """NDCG@k : récompense les bons produits placés en haut de la liste."""
    raise NotImplementedError


def catalog_coverage(recommendations: dict[str, list[str]], catalog_size: int) -> float:
    """Part du catalogue qui apparaît au moins une fois dans les recommandations."""
    raise NotImplementedError


# --- Évaluation d'un recommandeur ---

def evaluate(
    recommend: Callable[[str, int], list[str]],
    train: pd.DataFrame,
    test: pd.DataFrame,
    k: int = 5,
) -> dict[str, float]:
    """Applique le même protocole à n'importe quel recommandeur et renvoie ses scores moyens."""
    raise NotImplementedError
