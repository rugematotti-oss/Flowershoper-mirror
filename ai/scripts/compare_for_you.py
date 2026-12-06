"""Evaluate Person 3 Chosen for You variants using P2's temporal protocol."""

from pathlib import Path
import sys
import time

import pandas as pd

# Allow execution from the repository root.
AI_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(AI_DIR))

from flowshopper_ai.data import (
    load_catalog,
    load_orders,
    load_users,
    temporal_split,
)
from flowshopper_ai.evaluation import evaluate
from flowshopper_ai.recommenders.for_you import (
    fit_collaborative,
    recommend_for_you,
)
from flowshopper_ai.recommenders.similar import SimilarRecommender
from flowshopper_ai.safety import filter_safe, is_safe


K = 5


class CachedContentModel:
    """Cache content recommendations independently for each experiment."""

    def __init__(self, model):
        self.model = model
        self.idx = model.idx
        self.cache = {}

    def recommend(self, product_id, k=5, mode="blend", **kwargs):
        if kwargs:
            return self.model.recommend(
                product_id, k=k, mode=mode, **kwargs
            )

        key = (product_id, k, mode)

        if key not in self.cache:
            self.cache[key] = self.model.recommend(
                product_id, k=k, mode=mode
            )

        return self.cache[key]


def main():
    print("===== LOADING DATA =====")

    catalog = load_catalog()
    orders = load_orders()
    users = load_users().set_index("user_id")

    print(f"Catalogue products: {len(catalog)}")
    print(f"Order rows: {len(orders)}")
    print(f"Villagers: {len(users)}")

    # Apply the same stock eligibility to all recommendation methods.
    stock_values = pd.to_numeric(
        catalog["stock"], errors="coerce"
    ).fillna(0)

    in_stock_ids = set(
        catalog.loc[stock_values > 0, "id"]
    )

    print(f"In-stock catalogue products: {len(in_stock_ids)}")

    print("\n===== TEMPORAL SPLIT =====")

    train, test = temporal_split(orders, n_test_orders=1)

    # Chosen for You excludes previously purchased products.
    train_pairs = set(
        zip(train["user_id"], train["product_id"])
    )

    new_target_mask = [
        (user_id, product_id) not in train_pairs
        for user_id, product_id in zip(
            test["user_id"], test["product_id"]
        )
    ]

    new_test = test.loc[new_target_mask].copy()

    # Build the set of valid, safe and in-stock test targets.
    catalog_by_id = catalog.set_index("id", drop=False)
    safe_target_mask = []

    for row in new_test.itertuples(index=False):
        if row.user_id not in users.index:
            safe_target_mask.append(False)
            continue

        if row.product_id not in catalog_by_id.index:
            safe_target_mask.append(False)
            continue

        if row.product_id not in in_stock_ids:
            safe_target_mask.append(False)
            continue

        profile = users.loc[row.user_id]
        product = catalog_by_id.loc[row.product_id]

        safe_target_mask.append(
            is_safe(
                product,
                profile["declared_allergens"],
                profile["declared_diets"],
            )
        )

    safe_test = new_test.loc[safe_target_mask].copy()

    print(f"Training orders: {train['order_id'].nunique()}")
    print(f"Test orders: {test['order_id'].nunique()}")
    print(f"New test product rows: {len(new_test)}")
    print(f"Safe and in-stock test products: {len(safe_test)}")
    print(f"Users evaluated: {safe_test['user_id'].nunique()}")

    if safe_test.empty:
        raise RuntimeError(
            "No safe, in-stock, previously unseen test products available."
        )

    print("\n===== FIT CONTENT MODEL =====")

    # Convert numeric catalogue columns for SimilarRecommender.
    content_catalog = catalog.copy()

    numeric_columns = [
        "unit_price_bells",
        "stock",
        "energy_kcal",
        "fat_g",
        "saturated_fat_g",
        "sugars_g",
        "salt_g",
        "protein_g",
        "fiber_g",
    ]

    for column in numeric_columns:
        if column in content_catalog.columns:
            content_catalog[column] = pd.to_numeric(
                content_catalog[column],
                errors="coerce",
            )

    content_start = time.perf_counter()

    base_content_model = SimilarRecommender().fit(content_catalog)

    content_fit_seconds = time.perf_counter() - content_start

    print(f"Content model fit: {content_fit_seconds:.3f}s")

    print("\n===== FIT COLLABORATIVE MODELS =====")

    models = {}
    fit_times = {}

    for method in ("item_knn", "svd"):
        start = time.perf_counter()

        models[method] = fit_collaborative(
            train,
            method=method,
        )

        fit_times[method] = time.perf_counter() - start

        print(
            f"{method}: matrix={models[method].matrix.shape}, "
            f"fit={fit_times[method]:.3f}s"
        )

    variants = [
        ("content_only", "item_knn", 0.0),
        ("item_knn_hybrid", "item_knn", 0.5),
        ("item_knn_only", "item_knn", 1.0),
        ("svd_hybrid", "svd", 0.5),
        ("svd_only", "svd", 1.0),
    ]

    results = []

    print("\n===== EVALUATION =====")

    for variant, method, alpha in variants:
        model = models[method]

        # Each experiment receives its own empty cache.
        variant_content_model = CachedContentModel(
            base_content_model
        )

        def safe_recommend(
            user_id,
            k,
            current_model=model,
            current_alpha=alpha,
            current_content_model=variant_content_model,
        ):
            if user_id not in users.index:
                return []

            recommendations = recommend_for_you(
                current_model,
                current_content_model,
                user_id,
                k=k,
                alpha=current_alpha,
            )

            profile = users.loc[user_id]

            safe_recommendations = filter_safe(
                recommendations,
                catalog,
                profile["declared_allergens"],
                profile["declared_diets"],
            )

            return [
                product_id
                for product_id in safe_recommendations
                if product_id in in_stock_ids
            ]

        start = time.perf_counter()

        metrics = evaluate(
            safe_recommend,
            train,
            safe_test,
            k=K,
            catalog_size=len(in_stock_ids),
        )

        evaluation_seconds = time.perf_counter() - start

        evaluated_users = int(metrics["n_users"])

        average_evaluation_ms = (
            evaluation_seconds * 1000 / evaluated_users
            if evaluated_users
            else 0.0
        )

        row = {
            "variant": variant,
            "method": method,
            "alpha": alpha,
            "content_fit_seconds": content_fit_seconds,
            "collaborative_fit_seconds": fit_times[method],
            "evaluation_seconds": round(evaluation_seconds, 3),
            "average_evaluation_ms_per_user": round(
                average_evaluation_ms, 3
            ),
            "train_orders": int(train["order_id"].nunique()),
            "test_orders": int(test["order_id"].nunique()),
            "safe_test_products": len(safe_test),
            "catalog_size": len(catalog),
            "in_stock_catalog_size": len(in_stock_ids),
            **metrics,
        }

        results.append(row)

        print(
            f"{variant}: "
            f"Precision@{K}={metrics[f'precision@{K}']:.4f}, "
            f"Recall@{K}={metrics[f'recall@{K}']:.4f}, "
            f"NDCG@{K}={metrics[f'ndcg@{K}']:.4f}, "
            f"Coverage={metrics['coverage']:.4f}, "
            f"Evaluation={evaluation_seconds:.2f}s"
        )

    result_df = pd.DataFrame(results)

    report_dir = AI_DIR / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)

    report_path = report_dir / "for_you_comparison.csv"
    result_df.to_csv(report_path, index=False)

    print("\n===== FINAL COMPARISON =====")

    print(
        result_df[
            [
                "variant",
                "precision@5",
                "recall@5",
                "ndcg@5",
                "coverage",
                "evaluation_seconds",
            ]
        ].to_string(index=False)
    )

    print(f"\nReport saved: {report_path}")


if __name__ == "__main__":
    main()