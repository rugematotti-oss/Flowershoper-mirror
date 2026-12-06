# « Produits similaires » / « Remplacer par… » : similarité de contenu (TF-IDF sur nom+catégorie)

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def fit_similarity(catalog: pd.DataFrame, weights: dict[str, float] | None = None):
    texts = (
        catalog["name"].fillna("") + " " + catalog["subcategory"].fillna("") + " " + catalog["category"].fillna("")
    ).tolist()
    tfidf = TfidfVectorizer(min_df=1, ngram_range=(1, 2), max_features=5000)
    matrix = tfidf.fit_transform(texts)
    sim = cosine_similarity(matrix)
    return {"matrix": sim, "ids": catalog["id"].tolist(), "catalog": catalog.set_index("id")}


def recommend_similar(model, product_id: str, k: int = 5, exclude_same_product: bool = True) -> list[str]:
    ids = model["ids"]
    if product_id not in ids:
        return []
    idx = ids.index(product_id)
    scores = model["matrix"][idx].copy()
    scores[idx] = -1  # exclude self

    # Exclude same product in another size (same name prefix, different size)
    catalog = model["catalog"]
    if product_id in catalog.index:
        target_name = str(catalog.loc[product_id, "name"]).lower()[:20]
        for i, pid in enumerate(ids):
            if pid != product_id and pid in catalog.index:
                other_name = str(catalog.loc[pid, "name"]).lower()[:20]
                if other_name == target_name:
                    scores[i] = -1

    ranked = np.argsort(scores)[::-1]
    return [ids[i] for i in ranked[:k] if scores[i] > 0]


def similar_reason(product_id: str, similar_id: str, catalog: pd.DataFrame) -> str:
    try:
        src = catalog[catalog["id"] == product_id].iloc[0]
        tgt = catalog[catalog["id"] == similar_id].iloc[0]
        if src["subcategory"] == tgt["subcategory"]:
            return f"Même rayon : {src['subcategory']}"
        if src["category"] == tgt["category"]:
            return f"Même catégorie : {src['category']}"
    except (IndexError, KeyError):
        pass
    return "Produit similaire"
