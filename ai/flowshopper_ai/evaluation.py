# Protocole d'évaluation commun à toutes les fonctions : Precision@k, Recall@k, NDCG@k (P2)
import math
from collections.abc import Callable

import pandas as pd


# --- Métriques de classement ---

def precision_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    """Part des k premiers produits recommandés qui sont réellement achetés."""
    hits = sum(1 for p in recommended[:k] if p in relevant)
    return hits / k # divisé par k : se taire ou proposer moins de k produits est pénalisé


def recall_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    """Part des produits réellement achetés retrouvés dans les k premiers."""
    if not relevant:
            return 0.0
    hits = sum(1 for p in recommended[:k] if p in relevant)
    return hits / len(relevant)


def ndcg_at_k(recommended: list[str], relevant: set[str], k: int) -> float:
    """NDCG@k : récompense les bons produits placés en haut de la liste."""
    dcg = sum(
        1 / math.log2(rank + 2)
        for rank, p in enumerate(recommended[:k])
        if p in relevant 
    )
    ideal_hits = min(len(relevant), k)
    idcg = sum(1 / math.log2(rank + 2) for rank in range(ideal_hits))
    return dcg / idcg if idcg > 0 else 0.0


def catalog_coverage(recommendations: dict[str, list[str]], catalog_size: int) -> float:
    """Part du catalogue qui apparaît au moins une fois dans les recommandations."""
    if catalog_size <= 0:
        return 0.0
    distinct = {p for recs in recommendations.values() for p in recs}
    return len (distinct) / catalog_size


# --- Évaluation d'un recommandeur ---

def evaluate(
    recommend: Callable[[str, int], list[str]],
    train: pd.DataFrame,
    test: pd.DataFrame,
    k: int = 5,
    catalog_size: int | None = None, 
) -> dict[str, float]:
    """Applique le même protocole à n'importe quel recommandeur et renvoie ses scores moyens.

    `recommend(user_id, k)` doit renvoyer une liste d'identifiants produits (au plus k).
    Le recommandeur est construit en amont à partir de `train` uniquement ;
    `test` ne sert qu'à mesurer.
    """
    relevant_by_user = test.groupby("user_id")["product_id"].apply(set)

    precisions, recalls, ndcgs =[], [], []
    all_recs: dict[str, list[str]] = {}

    for user_id, relevant in relevant_by_user.items():
        recs = list(recommend(user_id, k))[:k]
        all_recs[user_id] = recs
        precisions.append(precision_at_k(recs, relevant, k))
        recalls.append(recall_at_k(recs, relevant, k))
        ndcgs.append(ndcg_at_k(recs, relevant, k))

    n = len(relevant_by_user)
    scores = {
        f"precision@{k}": sum(precisions) / n if n else 0.0,
        f"recall@{k}" : sum(recalls) / n if n else 0.0, 
        f"ndcg@{k}": sum(ndcgs) /  n if n else 0.0,
        "n_users": float(n),
    }
    if catalog_size is not None:
        scores["coverage"] =  catalog_coverage(all_recs, catalog_size)
    return scores

