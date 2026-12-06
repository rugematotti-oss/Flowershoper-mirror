"""Courbe qualité vs nombre de commandes pour de nouveaux villageois simulés."""

from pathlib import Path

import numpy as np
import pandas as pd

from flowshopper_ai.data import hide_history, load_catalog, load_orders, load_users, temporal_split
from flowshopper_ai.evaluation import evaluate
from flowshopper_ai.recommenders import buy_again as ba
from flowshopper_ai.recommenders.cold_start import recommend_cold_start
from flowshopper_ai.recommenders.popular import DISTINCT_VILLAGERS, fit_popular
from flowshopper_ai.safety import filter_safe

K = 5
N_ORDERS = [0, 1, 2, 3, 5, 10]
N_NEW = 200                    # nombre de nouveaux villageois simulés par tirage
SEEDS = [42, 43, 44, 45, 46]   # plusieurs tirages : on moyenne pour limiter le bruit
THRESHOLDS = [0.3, 0.5, 0.7]   # seuils de confiance comparés

orders = load_orders()
catalog = load_catalog()
users = load_users().set_index("user_id")
train, test = temporal_split(orders)
eval_users = sorted(test["user_id"].unique())
all_ids = catalog["id"].tolist()

_safe_cache = {}


def safe_ids(user_id):
    """Produits sûrs pour ce villageois selon safety.filter_safe (None = tout est sûr)."""
    if user_id not in _safe_cache:
        allergens = users.loc[user_id, "declared_allergens"]
        diets = users.loc[user_id, "declared_diets"]
        if allergens or diets:
            _safe_cache[user_id] = set(filter_safe(all_ids, catalog, allergens, diets))
        else:
            _safe_cache[user_id] = None
    return _safe_cache[user_id]


def safe(user_id, recs):
    """Même règle de sécurité (celle de safety.py) pour toutes les approches."""
    ok = safe_ids(user_id)
    return list(recs) if ok is None else [p for p in recs if p in ok]


def declared(user_id):
    row = users.loc[user_id]
    return {
        "declared_diets": row["declared_diets"],
        "declared_allergens": row["declared_allergens"],
        "favorite_categories": row["favorite_categories"],
    }


def fill(recs, fallback, k):
    """Complète une liste trop courte avec le fallback, sans doublon."""
    recs = list(recs)
    for p in fallback:
        if len(recs) >= k:
            break
        if p not in recs:
            recs.append(p)
    return recs[:k]


def run(seed):
    new_users = sorted(np.random.default_rng(seed).choice(eval_users, size=N_NEW, replace=False))
    # popularité et modèle viennent des AUTRES villageois : aucune fuite
    known = train[~train["user_id"].isin(new_users)]
    test_new = test[test["user_id"].isin(new_users)]

    pop = fit_popular(known, DISTINCT_VILLAGERS)    # trié du plus au moins populaire, égalités par identifiant
    pop_ranking = pop.index.tolist()
    model = ba.train_buy_again(ba.build_features(known), ba.DEFAULT_MODEL_NAME)
    cold = {u: recommend_cold_start(declared(u), catalog, pop, 3 * K) for u in new_users}

    rows = []
    for n in N_ORDERS:
        hist = hide_history(train[train["user_id"].isin(new_users)], list(new_users), keep_orders=n)

        # habitudes : produits les plus fréquents dans ses n premières commandes
        own = hist.groupby("user_id")["product_id"].apply(lambda s: s.value_counts().index.tolist()).to_dict()

        # « N'oubliez pas… » : classement complet, puis versions avec seuil de confiance
        ba_ranked = {}
        ba_conf = {th: {} for th in THRESHOLDS}
        X = ba.build_features(hist, with_labels=False)
        if len(X):
            X["score"] = model.predict_proba(X[ba.FEATURE_COLUMNS])[:, 1]
            X = ba.rank_candidates(X)
            ba_ranked = X.groupby("user_id")["product_id"].apply(list).to_dict()
            for th in THRESHOLDS:
                conf = X[X["score"] >= th]
                ba_conf[th] = conf.groupby("user_id")["product_id"].apply(list).to_dict()

        def habits(u):
            return safe(u, own.get(u, []))

        strategies = {
            "popularité globale": lambda u, k: safe(u, pop_ranking)[:k],
            "préférences déclarées": lambda u, k: cold[u][:k],
            "habitudes + préférences": lambda u, k: fill(habits(u)[:k], cold[u], k),
            "N'oubliez pas (sans seuil)": lambda u, k: fill(safe(u, ba_ranked.get(u, []))[:k], cold[u], k),
        }
        for th in THRESHOLDS:
            strategies[f"pipeline seuil {th}"] = (
                lambda u, k, th=th: fill(
                    fill(safe(u, ba_conf[th].get(u, []))[:k], habits(u), k), cold[u], k)
            )

        for name, fn in strategies.items():
            s = evaluate(fn, train, test_new, K)
            rows.append({"seed": seed, "n_commandes": n, "approche": name,
                         f"precision@{K}": s[f"precision@{K}"], f"ndcg@{K}": s[f"ndcg@{K}"]})
    return pd.DataFrame(rows)


df = pd.concat([run(seed) for seed in SEEDS], ignore_index=True)

for metric in (f"precision@{K}", f"ndcg@{K}"):
    print(f"\n=== {metric} (moyenne de {len(SEEDS)} tirages de {N_NEW} nouveaux villageois) ===")
    print(df.pivot_table(index="n_commandes", columns="approche", values=metric).round(3).to_string())

print(f"\n=== écart-type de precision@{K} entre tirages (un écart plus petit que ça n'est pas fiable) ===")
print(df.pivot_table(index="n_commandes", columns="approche", values=f"precision@{K}", aggfunc="std").round(3).to_string())

summary = df.groupby(["n_commandes", "approche"])[[f"precision@{K}", f"ndcg@{K}"]].agg(["mean", "std"])
summary.columns = [f"{metric}_{stat}" for metric, stat in summary.columns]
Path("reports").mkdir(exist_ok=True)
summary.round(4).to_csv("reports/cold_start_curve.csv")
