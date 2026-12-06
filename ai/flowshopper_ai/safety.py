# Filtre de sécurité appelé en dernier par toutes les fonctions : allergènes et régimes déclarés (P1)

import pandas as pd

# Séparateur des listes dans les CSV bruts (ex. « eggs|gluten|milk »)
LIST_SEP = "|"

# Les régimes ne s'appliquent qu'à ce qui se mange ou se boit (même choix que le cold start)
DIET_CATEGORIES = {"Food", "Beverages"}

# Catégories non comestibles : un champ allergènes vide veut dire « ne s'applique pas » (règle d'équipe du 04/12)
NON_EDIBLE_CATEGORIES = {"Household", "Personal Care", "Pet"}

# Labels acceptés pour chaque régime déclaré
DIET_LABELS = {
    "vegan": {"vegan"},
    "vegetarian": {"vegetarian", "vegan"},
    "gluten_free": {"gluten_free"},
}

# Raisons d'exclusion (utiles pour les tests et le back-office)
DECLARED_ALLERGEN = "declared_allergen"
UNKNOWN_ALLERGENS = "unknown_allergens"
DIET_NOT_MET = "diet_not_met"


def _as_set(value) -> set[str]:
    """Liste, ensemble ou chaîne « a|b » -> ensemble de valeurs propres ; vide ou NaN -> ensemble vide."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return set()
    if isinstance(value, str):
        value = value.split(LIST_SEP)
    return {str(v).strip().lower() for v in value if str(v).strip()}


def exclusion_reason(product: pd.Series, declared_allergens, declared_diets) -> str | None:
    """Renvoie pourquoi le produit est exclu pour ce villageois, ou None s'il est sûr."""
    allergens = _as_set(declared_allergens)
    diets = _as_set(declared_diets)
    product_allergens = _as_set(product.get("allergens"))

    # Allergènes : un allergène déclaré exclut ; un champ vide est inconnu donc non sûr,
    # sauf pour les catégories non comestibles où il ne s'applique pas
    if allergens:
        if not product_allergens and product.get("category") not in NON_EDIBLE_CATEGORIES:
            return UNKNOWN_ALLERGENS
        if allergens & product_allergens:
            return DECLARED_ALLERGEN

    # Régimes : chaque régime déclaré doit être porté par les labels du produit
    if diets and product.get("category") in DIET_CATEGORIES:
        labels = _as_set(product.get("labels"))
        for diet in diets:
            if not labels & DIET_LABELS.get(diet, {diet}):
                return DIET_NOT_MET
        if "gluten_free" in diets and "gluten" in product_allergens:
            return DIET_NOT_MET

    return None


def is_safe(product: pd.Series, declared_allergens, declared_diets) -> bool:
    """Vrai seulement si le produit ne contient aucun allergène déclaré et respecte les régimes.

    Un champ allergène vide d'un produit comestible (Food, Beverages, Baby...) est inconnu, donc jamais sûr ;
    pour Household, Personal Care et Pet, il ne s'applique pas.
    """
    return exclusion_reason(product, declared_allergens, declared_diets) is None


def filter_safe(
    product_ids: list[str],
    catalog: pd.DataFrame,
    declared_allergens,
    declared_diets,
) -> list[str]:
    """Retire d'une liste de recommandations tous les produits non sûrs, en gardant l'ordre.

    Un produit absent du catalogue est retiré aussi : on ne peut pas vérifier ses allergènes.
    """
    # Index par identifiant pour retrouver chaque produit
    products = catalog.set_index("id", drop=False)
    kept = []
    for product_id in product_ids:
        if product_id not in products.index:
            continue
        if is_safe(products.loc[product_id], declared_allergens, declared_diets):
            kept.append(product_id)
    return kept


def safe_mask(catalog: pd.DataFrame, declared_allergens, declared_diets) -> pd.Series:
    """Masque booléen des produits sûrs du catalogue, pour filtrer avant de classer."""
    return catalog.apply(lambda product: is_safe(product, declared_allergens, declared_diets), axis=1)
