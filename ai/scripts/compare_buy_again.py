"""Compare les approches « N'oubliez pas… » à des baselines, avec le protocole commun."""

import time
from pathlib import Path

import pandas as pd

from flowshopper_ai.data import load_catalog, load_orders, temporal_split
from flowshopper_ai.evaluation import evaluate
from flowshopper_ai.recommenders.buy_again import (
    FEATURE_COLUMNS, MODEL_NAMES, build_features, rank_candidates, train_buy_again,
)
from flowshopper_ai.recommenders.usual import FREQUENCY, RECENCY, fit_usual, recommend_usual

K = 5

orders = load_orders()
train, test = temporal_split(orders)
catalog_size = len(load_catalog())

X_train = build_features(train)                       # entraînement : commandes < test
X_infer = build_features(train, with_labels=False)    # prédiction de la commande test
by_user = {u: g for u, g in X_infer.groupby("user_id")}


def baseline(column):
    """Baseline locale : classe les produits déjà achetés selon une seule colonne (égalités : identifiant)."""
    ranked = {
        u: g.sort_values([column, "product_id"], ascending=[False, True])["product_id"].tolist()
        for u, g in by_user.items()
    }
    return lambda user_id, k: ranked.get(user_id, [])[:k]


def usual_baseline(method):
    """Baseline « usuels » du module partagé (usual.py), calculée sur train uniquement."""
    scores = fit_usual(train, method)
    return lambda user_id, k: recommend_usual(scores, user_id, k)


def model_recommender(model):
    """Score tous les candidats d'un coup (égalités départagées par rank_candidates)."""
    scores = model.predict_proba(X_infer[FEATURE_COLUMNS])[:, 1]
    ranked = (rank_candidates(X_infer.assign(score=scores))
              .groupby("user_id")["product_id"].apply(list).to_dict())
    return lambda user_id, k: ranked.get(user_id, [])[:k]


results = {}
# Baselines locales (rappel des chiffres précédents, sert de contrôle croisé)
results["baseline locale : fréquence (share_all)"] = evaluate(baseline("share_all"), train, test, K, catalog_size)
results["baseline locale : récente (share_last5)"] = evaluate(baseline("share_last5"), train, test, K, catalog_size)
# Baselines « usuels » du module partagé : celles que le classifieur doit battre
results["baseline usuels : fréquence"] = evaluate(usual_baseline(FREQUENCY), train, test, K, catalog_size)
results["baseline usuels : récence"] = evaluate(usual_baseline(RECENCY), train, test, K, catalog_size)

for name in MODEL_NAMES:
    t0 = time.time()
    model = train_buy_again(X_train, name)
    fit_s = time.time() - t0
    results[name] = evaluate(model_recommender(model), train, test, K, catalog_size)
    results[name]["fit_seconds"] = round(fit_s, 1)
    print(f"{name} : terminé en {fit_s:.0f}s")

table = pd.DataFrame(results).T[[f"precision@{K}", f"recall@{K}", f"ndcg@{K}", "coverage", "fit_seconds"]]
print(table.round(4).to_string())

Path("reports").mkdir(exist_ok=True)
table.round(4).to_csv("reports/buy_again_comparison.csv")
