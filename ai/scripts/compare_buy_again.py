"""Compare les approches « N'oubliez pas… » à des baselines, avec le protocole commun."""

import time

import pandas as pd

from flowshopper_ai.data import load_catalog, load_orders, temporal_split
from flowshopper_ai.evaluation import evaluate
from flowshopper_ai.recommenders.buy_again import (
    MODEL_NAMES, build_features, recommend_buy_again, train_buy_again,
)

K = 5

orders = load_orders()
train, test = temporal_split(orders)
catalog_size = len(load_catalog())

X_train = build_features(train)                       # entraînement : commandes < test
X_infer = build_features(train, with_labels=False)    # prédiction de la commande test
by_user = {u: g for u, g in X_infer.groupby("user_id")}


def baseline(column):
    """Trie les produits déjà achetés selon une seule colonne (en attendant la baseline de P1)."""
    ranked = {u: g.sort_values(column, ascending=False)["product_id"].tolist() for u, g in by_user.items()}
    return lambda user_id, k: ranked.get(user_id, [])[:k]


results = {}
results["baseline : fréquence (share_all)"] = evaluate(baseline("share_all"), train, test, K, catalog_size)
results["baseline : récente (share_last5)"] = evaluate(baseline("share_last5"), train, test, K, catalog_size)

for name in MODEL_NAMES:
    t0 = time.time()
    model = train_buy_again(X_train, name)
    fit_s = time.time() - t0
    # threshold=0.0 : on compare le CLASSEMENT ; le seuil de confiance est étudié à part
    recommend = lambda u, k, m=model: recommend_buy_again(m, X_infer, u, k, threshold=0.0)
    results[name] = evaluate(recommend, train, test, K, catalog_size)
    results[name]["fit_seconds"] = round(fit_s, 1)
    print(f"{name} : terminé en {fit_s:.0f}s")

table = pd.DataFrame(results).T[[f"precision@{K}", f"recall@{K}", f"ndcg@{K}", "coverage", "fit_seconds"]]
print(table.round(4).to_string())
from pathlib import Path
Path("reports").mkdir(exist_ok=True)
table.round(4).to_csv("reports/buy_again_comparison.csv")