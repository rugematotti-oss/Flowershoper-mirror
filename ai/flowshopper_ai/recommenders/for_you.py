
"""Hybrid 'Chosen for you' recommender: collaborative filtering + content."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class CollaborativeModel:
    method: str
    matrix: csr_matrix
    user_ids: list
    product_ids: list
    user_index: dict
    product_index: dict
    item_similarity: np.ndarray | None = None
    svd: TruncatedSVD | None = None
    user_history: dict | None = None


def fit_collaborative(
    orders: pd.DataFrame,
    method: str = "item_knn",
) -> CollaborativeModel:
    """Train item-kNN or TruncatedSVD from villager purchase history."""
    if method not in {"item_knn", "svd"}:
        raise ValueError("method must be 'item_knn' or 'svd'")

    required = {"user_id", "product_id", "quantity"}
    missing = required - set(orders.columns)
    if missing:
        raise ValueError(f"Missing required order columns: {sorted(missing)}")

    data = orders[list(required)].copy()

    if data[["user_id", "product_id"]].isna().any().any():
        raise ValueError("user_id and product_id cannot be missing")

    data["quantity"] = pd.to_numeric(data["quantity"], errors="raise")
    if (
        not np.isfinite(data["quantity"]).all()
        or (data["quantity"] <= 0).any()
    ):
        raise ValueError("quantity must contain positive finite values")

    data = (
        data.groupby(["user_id", "product_id"], as_index=False)["quantity"]
        .sum()
    )

    user_ids = data["user_id"].drop_duplicates().tolist()
    product_ids = data["product_id"].drop_duplicates().tolist()
    user_index = {value: i for i, value in enumerate(user_ids)}
    product_index = {value: i for i, value in enumerate(product_ids)}

    rows = data["user_id"].map(user_index).to_numpy()
    cols = data["product_id"].map(product_index).to_numpy()
    values = data["quantity"].to_numpy(dtype=float)

    matrix = csr_matrix(
        (values, (rows, cols)),
        shape=(len(user_ids), len(product_ids)),
        dtype=float,
    )

    model = CollaborativeModel(
        method=method,
        matrix=matrix,
        user_ids=user_ids,
        product_ids=product_ids,
        user_index=user_index,
        product_index=product_index,
        user_history={
            user: set(group["product_id"])
            for user, group in data.groupby("user_id")
        },
    )

    if matrix.shape[0] == 0 or matrix.shape[1] == 0:
        return model

    if method == "item_knn":
        model.item_similarity = cosine_similarity(matrix.T)
    else:
        # SVD needs at least two users and two products.
        max_components = min(matrix.shape) - 1
        if max_components >= 1:
            model.svd = TruncatedSVD(
                n_components=min(50, max_components),
                random_state=42,
            )
            model.svd.fit(matrix)

    return model


def _collaborative_scores(model: CollaborativeModel, villager_id):
    """Return one collaborative score per catalogue product."""
    scores = np.zeros(len(model.product_ids), dtype=float)

    user_idx = model.user_index.get(villager_id)
    if user_idx is None:
        return scores

    if model.method == "item_knn" and model.item_similarity is not None:
        scores = np.asarray(
            model.matrix[user_idx] @ model.item_similarity
        ).ravel()

    elif model.method == "svd" and model.svd is not None:
        user_vector = model.svd.transform(model.matrix[user_idx])
        scores = (user_vector @ model.svd.components_).ravel()

    return scores


def _content_scores(content_model, model, villager_id):
    """Aggregate content recommendations from the villager's purchased items."""
    scores = {product_id: 0.0 for product_id in model.product_ids}

    if content_model is None:
        return scores

    history = model.user_history.get(villager_id, set())
    if not history:
        return scores

    for seed_id in history:
        if seed_id not in content_model.idx:
            continue

        recommendations = content_model.recommend(
            seed_id,
            k=20,
            mode="blend",
        )

        for item in recommendations:
            product_id = item["product_id"]
            scores[product_id] = max(
                scores.get(product_id, 0.0),
                float(item["score"]),
            )

    return scores


def _normalize(values):
    """Scale finite scores to [0, 1]."""
    values = np.asarray(values, dtype=float)
    values = np.nan_to_num(values, nan=0.0, posinf=0.0, neginf=0.0)

    minimum = values.min(initial=0.0)
    maximum = values.max(initial=0.0)

    if maximum - minimum <= 1e-12:
        return (values > 0).astype(float)

    return (values - minimum) / (maximum - minimum)


def recommend_for_you_detailed(
    collab_model: CollaborativeModel,
    content_model,
    villager_id: str,
    k: int = 5,
    alpha: float = 0.5,
) -> list[str]:
    """Combine collaborative and content scores; exclude purchased products."""
    if k < 1:
        raise ValueError("k must be at least 1")
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be between 0 and 1")

    if villager_id not in collab_model.user_index:
        return []

    history = collab_model.user_history.get(villager_id, set())

    candidates = [
        product_id
        for product_id in collab_model.product_ids
        if product_id not in history
    ]

    if not candidates:
        return []

    candidate_indices = [
        collab_model.product_index[product_id]
        for product_id in candidates
    ]

    # Calculate only the channels required by the selected configuration.
    collab_norm = None
    content_norm = None

    if alpha > 0:
        collab_raw = _collaborative_scores(
            collab_model, villager_id
        )
        collab_norm = _normalize(collab_raw[candidate_indices])

    if alpha < 1:
        content_raw_map = _content_scores(
            content_model, collab_model, villager_id
        )
        content_raw = np.array([
            content_raw_map.get(product_id, 0.0)
            for product_id in candidates
        ])
        content_norm = _normalize(content_raw)

    if alpha == 0:
        # Strict content-only mode.
        combined = content_norm

    elif alpha == 1:
        # Strict collaborative-only mode.
        combined = collab_norm

    else:
        has_collab = np.any(collab_norm > 0)
        has_content = np.any(content_norm > 0)

        if has_collab and has_content:
            combined = (
                alpha * collab_norm
                + (1.0 - alpha) * content_norm
            )
        elif has_collab:
            combined = collab_norm
        elif has_content:
            combined = content_norm
        else:
            return []

    ranked_positions = sorted(
        range(len(candidates)),
        key=lambda position: combined[position],
        reverse=True,
    )

    return [
    {
        "product_id": candidates[position],
        "score": round(float(combined[position]), 4),
    }
    for position in ranked_positions[:k]
    if combined[position] > 0
]

def recommend_for_you(
    collab_model: CollaborativeModel,
    content_model,
    villager_id: str,
    k: int = 5,
    alpha: float = 0.5,
) -> list[str]:
    """Return product IDs for backward compatibility."""
    results = recommend_for_you_detailed(
        collab_model=collab_model,
        content_model=content_model,
        villager_id=villager_id,
        k=k,
        alpha=alpha,
    )

    return [item["product_id"] for item in results]