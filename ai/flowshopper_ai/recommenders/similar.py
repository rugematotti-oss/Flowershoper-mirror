# « Produits similaires » / « Remplacer par… » : similarité de contenu uniquement (P3)

import pandas as pd


def fit_similarity(catalog: pd.DataFrame, weights: dict[str, float] | None = None):
    """Prépare les similarités texte (TF-IDF) et numériques (prix unitaire, nutrition, Nutri-Score)."""
    raise NotImplementedError


def recommend_similar(model, product_id: str, k: int = 5, exclude_same_product: bool = True) -> list[str]:
    """Renvoie les k produits les plus proches, sans « même produit, autre taille »."""
    raise NotImplementedError
