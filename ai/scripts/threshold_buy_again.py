"""Seuil de confiance « N'oubliez pas… » : choisi sur une validation interne, confirmé sur le test."""

import pandas as pd

from flowshopper_ai.data import load_orders, temporal_split
from flowshopper_ai.recommenders.buy_again import (
    FEATURE_COLUMNS, build_features, rank_candidates, train_buy_again,
)

K = 5
THRESHOLDS = [0.0, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]
MODEL = "gradient_boosting"


def threshold_table(model, history, truth_orders):
    """Pour chaque seuil : combien de produits proposés, à combien de villageois, et leur précision."""
    truth = truth_orders.groupby("user_id")["product_id"].apply(set).to_dict()
    X = build_features(history, with_labels=False)
    X = X[X["user_id"].isin(truth)].copy()
    X["score"] = model.predict_proba(X[FEATURE_COLUMNS])[:, 1]

    top = rank_candidates(X).groupby("user_id").head(K).copy()
    top["hit"] = [p in truth[u] for u, p in zip(top["user_id"], top["product_id"])]
    n_users = len(truth)

    rows = []
    for th in THRESHOLDS:
        shown = top[top["score"] >= th]
        rows.append({
            "seuil": th,
            "produits proposés / villageois": round(len(shown) / n_users, 2),
            "villageois avec >= 1 suggestion": round(shown["user_id"].nunique() / n_users, 3),
            "précision des produits proposés": round(shown["hit"].mean(), 3) if len(shown) else float("nan"),
        })
    return pd.DataFrame(rows).set_index("seuil")


orders = load_orders()
train, test = temporal_split(orders)

# 1) validation interne : on cache la dernière commande de train, jamais le test
inner_train, inner_val = temporal_split(train)
inner_model = train_buy_again(build_features(inner_train), MODEL)
print("=== VALIDATION (c'est ici qu'on choisit le seuil) ===")
print(threshold_table(inner_model, inner_train, inner_val).to_string())

# 2) confirmation sur le test, avec un modèle entraîné sur tout train
final_model = train_buy_again(build_features(train), MODEL)
print("\n=== TEST (confirmation, on ne choisit rien ici) ===")
print(threshold_table(final_model, train, test).to_string())
