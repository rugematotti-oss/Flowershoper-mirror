# Filtre de sécurité appelé en dernier par toutes les fonctions : allergènes et régimes déclarés (P1)

import pandas as pd


def is_safe(product: pd.Series, declared_allergens: set[str], declared_diets: set[str]) -> bool:
    """Vrai seulement si le produit ne contient aucun allergène déclaré et respecte les régimes.

    Un champ allergène inconnu n'est jamais considéré comme sûr.
    """
    raise NotImplementedError


def filter_safe(
    product_ids: list[str],
    catalog: pd.DataFrame,
    declared_allergens: set[str],
    declared_diets: set[str],
) -> list[str]:
    """Retire d'une liste de recommandations tous les produits non sûrs, en gardant l'ordre."""
    raise NotImplementedError
