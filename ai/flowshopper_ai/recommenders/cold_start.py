# Nouveau villageois : popularité, préférences déclarées puis bascule selon l'historique (P2)

import pandas as pd

from flowshopper_ai.safety import filter_safe

# Seuils de bascule, déduits de la courbe qualité vs nombre de commandes (reports/cold_start_curve.csv)
MIN_ORDERS_BLEND = 1       # à partir de 1 commande : préférences + ce qu'il a acheté
MIN_ORDERS_HISTORY = 2     # à partir de 2 commandes : « N'oubliez pas… » (puis « Picked for you »)


def recommend_cold_start(
    preferences: dict,
    catalog: pd.DataFrame,
    popular_scores: pd.Series,
    k: int = 5,
) -> list[str]:
    """Recommande à partir des seules préférences déclarées (régimes, allergies, catégories).

    Seules les clés `declared_diets`, `declared_allergens` et `favorite_categories` sont lues :
    tout le reste du dictionnaire est ignoré. `popular_scores` vient de `popular.fit_popular`.

    La sécurité (allergènes et régimes déclarés, règle commune de l'équipe pour les champs vides)
    est celle de `safety.filter_safe` : il n'y a aucune règle locale.
    """
    diets = list(preferences.get("declared_diets") or [])
    allergens = list(preferences.get("declared_allergens") or [])
    favorites = set(preferences.get("favorite_categories") or [])

    df = catalog
    # 1. Sécurité : seuls les produits sûrs pour ce villageois restent candidats
    if allergens or diets:
        safe_ids = set(filter_safe(df["id"].tolist(), df, allergens, diets))
        df = df[df["id"].isin(safe_ids)]

    # 2. Les produits des catégories favorites d'abord, puis la popularité (égalités : identifiant)
    df = df.assign(
        popularity=df["id"].map(popular_scores).fillna(0),
        favorite=df["category"].isin(favorites) | df["subcategory"].isin(favorites),
    )
    df = df.sort_values(["favorite", "popularity", "id"], ascending=[False, False, True])
    return df["id"].head(k).tolist()


def choose_strategy(n_orders: int) -> str:
    """Choisit l'approche à utiliser selon le nombre de commandes du villageois."""
    if n_orders < MIN_ORDERS_BLEND:
        return "declared_preferences"       # aucun historique : préférences + popularité
    if n_orders < MIN_ORDERS_HISTORY:
        return "preferences_and_history"    # peu d'historique : on mélange
    return "history"                        # assez d'historique : buy_again + for_you
