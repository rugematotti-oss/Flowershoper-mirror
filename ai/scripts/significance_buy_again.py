"""Les écarts avec la baseline « usuels » sont-ils réels ? Bootstrap apparié sur les villageois."""

import numpy as np

from flowshopper_ai.data import load_orders, temporal_split
from flowshopper_ai.evaluation import precision_at_k
from flowshopper_ai.recommenders.buy_again import (
    FEATURE_COLUMNS, build_features, rank_candidates, train_buy_again,
)
from flowshopper_ai.recommenders.usual import RECENCY, fit_usual, recommend_usual

K = 5
N_BOOT = 2000
SEED = 0

orders = load_orders()
train, test = temporal_split(orders)
X_train = build_features(train)
X_infer = build_features(train, with_labels=False)
relevant = test.groupby("user_id")["product_id"].apply(set)


def model_recommender(model):
    scores = model.predict_proba(X_infer[FEATURE_COLUMNS])[:, 1]
    ranked = (rank_candidates(X_infer.assign(score=scores))
              .groupby("user_id")["product_id"].apply(list).to_dict())
    return lambda user_id, k: ranked.get(user_id, [])[:k]


def per_user_precision(recommend):
    """precision@K de chaque villageois évalué (même ordre pour tous les recommandeurs)."""
    return np.array([
        precision_at_k(list(recommend(u, K))[:K], rel, K) for u, rel in relevant.items()
    ])


usual = fit_usual(train, RECENCY)
scores = {"usuels (récence)": per_user_precision(lambda u, k: recommend_usual(usual, u, k))}
for name in ("logistic_regression", "random_forest", "gradient_boosting"):
    scores[name] = per_user_precision(model_recommender(train_buy_again(X_train, name)))

n = len(relevant)
rng = np.random.default_rng(SEED)
boot = rng.integers(0, n, size=(N_BOOT, n))   # mêmes villageois tirés pour toutes les comparaisons


def compare(a, b):
    diff = scores[a] - scores[b]
    means = diff[boot].mean(axis=1)
    low, high = np.percentile(means, [2.5, 97.5])
    return diff.mean(), low, high, (means > 0).mean()


print(f"precision@{K}, {n} villageois, {N_BOOT} rééchantillonnages (écart moyen et intervalle à 95 %)")
print(f"{'comparaison':<52}{'écart':>9}{'IC 95 %':>20}{'écart > 0':>11}")
for a, b in [
    ("gradient_boosting", "usuels (récence)"),
    ("random_forest", "usuels (récence)"),
    ("logistic_regression", "usuels (récence)"),
    ("gradient_boosting", "random_forest"),
]:
    d, lo, hi, share = compare(a, b)
    print(f"{a + '  contre  ' + b:<52}{d:>+9.4f}{f'[{lo:+.4f} ; {hi:+.4f}]':>20}{share:>10.0%}")
print("\nUn écart n'est établi que si l'intervalle ne contient pas 0.")
