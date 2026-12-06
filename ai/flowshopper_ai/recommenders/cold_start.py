# Nouveau villageois : popularité, préférences déclarées puis bascule selon l'historique (P2)

import pandas as pd

# Seuils de bascule PROVISOIRES : à fixer avec la courbe qualité vs nombre de commandes
MIN_ORDERS_BLEND = 1       # à partir de 1 commande : préférences + ce qu'il a acheté
MIN_ORDERS_HISTORY = 2     # à partir de 2 commandes : « N'oubliez pas… » (voir reports/cold_start_curve.csv)

# Les régimes (vegan, vegetarian...) n'ont de sens que pour l'alimentaire
DIET_CATEGORIES = {"Food", "Beverages"}


def popularity_scores(orders: pd.DataFrame) -> pd.Series:
    """Provisoire (en attendant P1) : nombre de villageois différents ayant acheté chaque produit."""
    return orders.groupby("product_id")["user_id"].nunique()


def _with_implied(labels) -> set:
    """Un produit vegan est aussi végétarien."""
    labels = set(labels)
    if "vegan" in labels:
        labels.add("vegetarian")
    return labels


def recommend_cold_start(
    preferences: dict,
    catalog: pd.DataFrame,
    popular_scores: pd.Series,
    k: int = 5,
) -> list[str]:
    """Recommande à partir des seules préférences déclarées (régimes, allergies, catégories).

    Seules les clés `declared_diets`, `declared_allergens` et `favorite_categories` sont lues :
    tout le reste du dictionnaire est ignoré.
    """
    diets = set(preferences.get("declared_diets") or [])
    allergens = set(preferences.get("declared_allergens") or [])
    favorites = set(preferences.get("favorite_categories") or [])

    df = catalog.copy()

    # 1. Sécurité : un allergène déclaré n'est JAMAIS recommandé
    if allergens:
        df = df[~df["allergens"].apply(lambda a: bool(allergens & set(a)))]

    # 2. Régimes déclarés : le produit doit porter tous les labels demandés
    if diets:
        is_food = df["category"].isin(DIET_CATEGORIES)
        meets_diets = df["labels"].apply(lambda labels: diets <= _with_implied(labels))
        df = df[~is_food | meets_diets]

    # 3. Popularité, avec les catégories favorites d'abord (si déclarées)
    df = df.assign(
        popularity=df["id"].map(popular_scores).fillna(0),
        favorite=df["category"].isin(favorites) | df["subcategory"].isin(favorites),
    )
    df = df.sort_values(["favorite", "popularity"], ascending=False)
    return df["id"].head(k).tolist()


def choose_strategy(n_orders: int) -> str:
    """Choisit l'approche à utiliser selon le nombre de commandes du villageois."""
    if n_orders < MIN_ORDERS_BLEND:
        return "declared_preferences"       # aucun historique : préférences + popularité
    if n_orders < MIN_ORDERS_HISTORY:
        return "preferences_and_history"    # peu d'historique : on mélange
    return "history"                        # assez d'historique : buy_again + for_you