# « Vos habituels » : fréquence et récence d'achat par villageois (baseline, P1)

import pandas as pd

from flowshopper_ai.reasons import bought_before_reason, usual_reason
from flowshopper_ai.safety import filter_safe

# Les deux façons de classer les habituels, comparées dans 02_baseline.ipynb
FREQUENCY = "frequency"  # nombre de commandes qui contiennent le produit
RECENCY = "recency"      # même chose, mais une commande ancienne compte moins
VARIANTS = (FREQUENCY, RECENCY)

# Une commande vieille de HALF_LIFE_DAYS jours compte pour moitié (≈ 3 commandes, une tous les 11 jours en moyenne)
HALF_LIFE_DAYS = 30.0

# Nombre de dernières commandes regardées pour la raison « dans 8 de vos 10 dernières commandes »
LAST_ORDERS = 10


# --- Calcul des scores ---

def fit_usual(
    orders: pd.DataFrame,
    method: str = FREQUENCY,
    half_life_days: float = HALF_LIFE_DAYS,
    last_orders: int = LAST_ORDERS,
) -> pd.DataFrame:
    """Score chaque couple (villageois, produit) par fréquence, pondérée ou non par la récence.

    Les âges sont mesurés depuis la dernière commande du villageois dans `orders` :
    seul l'historique fourni est utilisé, donc aucune fuite quand on passe le jeu d'entraînement.
    Renvoie un tableau indexé par villageois, trié du plus au moins habituel, avec les colonnes
    `product_id`, `score`, `times_bought`, `times_in_last` et `last_orders` (pour la raison).
    """
    if method not in VARIANTS:
        raise ValueError(f"Variante inconnue : {method} (attendu : {', '.join(VARIANTS)})")

    # Une ligne par (commande, produit), avec le rang de la commande en partant de la fin
    lines = orders.drop_duplicates(["order_id", "product_id"])[
        ["user_id", "order_id", "order_number", "order_date", "product_id"]
    ].copy()
    per_order = lines.drop_duplicates("order_id")[["user_id", "order_id", "order_number", "order_date"]].copy()
    per_order["rank_from_end"] = per_order.groupby("user_id")["order_number"].rank(method="first", ascending=False)
    per_order["n_orders"] = per_order.groupby("user_id")["order_id"].transform("count")
    lines = lines.merge(per_order[["order_id", "rank_from_end", "n_orders"]], on="order_id")

    # Poids d'une commande : 1 en fréquence, décroissance exponentielle avec l'âge en récence
    if method == RECENCY:
        last_date = pd.to_datetime(lines.groupby("user_id")["order_date"].transform("max"))
        age_days = (last_date - pd.to_datetime(lines["order_date"])).dt.days
        lines["weight"] = 0.5 ** (age_days / half_life_days)
    else:
        lines["weight"] = 1.0
    lines["in_last"] = lines["rank_from_end"] <= last_orders

    # Agrégation par (villageois, produit)
    scores = lines.groupby(["user_id", "product_id"]).agg(
        score=("weight", "sum"),
        times_bought=("order_id", "count"),
        times_in_last=("in_last", "sum"),
        n_orders=("n_orders", "first"),
    ).reset_index()
    scores["last_orders"] = scores["n_orders"].clip(upper=last_orders).astype(int)
    scores["times_in_last"] = scores["times_in_last"].astype(int)
    scores = scores.drop(columns="n_orders")

    # Tri : meilleur score d'abord, puis identifiant produit pour un résultat stable
    scores = scores.sort_values(["user_id", "score", "product_id"], ascending=[True, False, True])
    return scores.set_index("user_id")


# --- Recommandation ---

def _villager_rows(scores: pd.DataFrame, villager_id: str) -> pd.DataFrame:
    """Lignes d'un villageois ; vide s'il n'a aucun historique."""
    if villager_id not in scores.index:
        return scores.iloc[0:0]
    return scores.loc[[villager_id]]


def recommend_usual(
    scores: pd.DataFrame,
    villager_id: str,
    k: int = 5,
    catalog: pd.DataFrame | None = None,
    declared_allergens=(),
    declared_diets=(),
) -> list[str]:
    """Renvoie les k produits habituels d'un villageois.

    Liste vide si le villageois n'a pas d'historique : c'est à l'appelant de basculer
    sur le cold start ou de renvoyer l'erreur NOT_ENOUGH_HISTORY.
    """
    ranked = _villager_rows(scores, villager_id)["product_id"].tolist()
    if declared_allergens or declared_diets:
        if catalog is None:
            raise ValueError("Le catalogue est nécessaire pour appliquer le filtre de sécurité")
        ranked = filter_safe(ranked, catalog, declared_allergens, declared_diets)
    return ranked[:k]


def recommend_usual_with_reasons(
    scores: pd.DataFrame,
    villager_id: str,
    k: int = 5,
    catalog: pd.DataFrame | None = None,
    declared_allergens=(),
    declared_diets=(),
) -> list[dict]:
    """Même liste que `recommend_usual`, avec le score et la raison de chaque produit (format de l'API)."""
    product_ids = recommend_usual(scores, villager_id, k, catalog, declared_allergens, declared_diets)
    rows = _villager_rows(scores, villager_id).set_index("product_id")
    items = []
    for product_id in product_ids:
        row = rows.loc[product_id]
        if row["times_in_last"] > 0:
            reason = usual_reason(int(row["times_in_last"]), int(row["last_orders"]))
        else:
            reason = bought_before_reason(int(row["times_bought"]))
        items.append({"product_id": product_id, "score": round(float(row["score"]), 4), "reason": reason})
    return items
