# « Populaires sur l'île » : popularité globale puis par catégorie (baseline, P1)

import pandas as pd

from flowshopper_ai.reasons import popular_reason
from flowshopper_ai.safety import filter_safe

# Les deux façons de compter la popularité, comparées dans 02_baseline.ipynb
PURCHASES = "purchases"                    # nombre de fois où le produit a été commandé
DISTINCT_VILLAGERS = "distinct_villagers"  # nombre de villageois différents qui l'ont acheté
VARIANTS = (PURCHASES, DISTINCT_VILLAGERS)

# Nombre de produits vérifiés à la fois par le filtre de sécurité
CHUNK_SIZE = 50


# --- Calcul des scores ---

def fit_popular(orders: pd.DataFrame, by: str = PURCHASES) -> pd.Series:
    """Calcule un score de popularité par produit (`purchases` ou `distinct_villagers`).

    Une ligne de commande compte pour un achat, quelle que soit la quantité :
    six bouteilles d'eau d'un coup ne valent pas six villageois.
    Le résultat est trié du plus au moins populaire (à égalité, par identifiant).
    """
    if by == PURCHASES:
        scores = orders.groupby("product_id")["order_id"].nunique()
    elif by == DISTINCT_VILLAGERS:
        scores = orders.groupby("product_id")["user_id"].nunique()
    else:
        raise ValueError(f"Variante inconnue : {by} (attendu : {', '.join(VARIANTS)})")
    scores = scores.rename("score").rename_axis("product_id")
    return scores.reset_index().sort_values(["score", "product_id"], ascending=[False, True]).set_index("product_id")["score"]


# --- Recommandation ---

def _in_category(scores: pd.Series, catalog: pd.DataFrame, category: str) -> pd.Series:
    """Garde les produits d'une catégorie ou d'un rayon (sous-catégorie)."""
    match = catalog[(catalog["category"] == category) | (catalog["subcategory"] == category)]
    return scores[scores.index.isin(match["id"])]


def recommend_popular(
    scores: pd.Series,
    k: int = 5,
    category: str | None = None,
    catalog: pd.DataFrame | None = None,
    declared_allergens=(),
    declared_diets=(),
) -> list[str]:
    """Renvoie les k produits les plus populaires, éventuellement dans une catégorie.

    Le filtre de sécurité est appliqué en dernier quand le villageois a déclaré
    des allergies ou des régimes : on prend alors les suivants dans le classement.
    """
    if category is not None or declared_allergens or declared_diets:
        if catalog is None:
            raise ValueError("Le catalogue est nécessaire pour filtrer par catégorie ou par sécurité")
    if category is not None:
        scores = _in_category(scores, catalog, category)

    ranked = scores.index.tolist()
    if not (declared_allergens or declared_diets):
        return ranked[:k]

    # Filtre par paquets : on ne vérifie que le haut du classement, jusqu'à avoir k produits sûrs
    safe = []
    for start in range(0, len(ranked), CHUNK_SIZE):
        chunk = ranked[start : start + CHUNK_SIZE]
        safe += filter_safe(chunk, catalog, declared_allergens, declared_diets)
        if len(safe) >= k:
            break
    return safe[:k]


def recommend_popular_with_reasons(
    scores: pd.Series,
    by: str = PURCHASES,
    k: int = 5,
    category: str | None = None,
    catalog: pd.DataFrame | None = None,
    declared_allergens=(),
    declared_diets=(),
) -> list[dict]:
    """Même liste que `recommend_popular`, avec le score et la raison de chaque produit (format de l'API)."""
    product_ids = recommend_popular(scores, k, category, catalog, declared_allergens, declared_diets)
    items = []
    for product_id in product_ids:
        score = scores[product_id]
        if by == DISTINCT_VILLAGERS:
            reason = popular_reason(category, n_villagers=int(score))
        else:
            reason = popular_reason(category)
        items.append({"product_id": product_id, "score": float(score), "reason": reason})
    return items
