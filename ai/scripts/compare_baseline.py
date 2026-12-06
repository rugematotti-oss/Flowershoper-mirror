# Compare les 4 variantes de la baseline (populaires, habituels) avec le protocole commun de P2 (P1)

import time
from pathlib import Path

import pandas as pd

from flowshopper_ai.data import load_catalog, load_orders, load_users, temporal_split
from flowshopper_ai.evaluation import evaluate
from flowshopper_ai.recommenders.popular import DISTINCT_VILLAGERS, PURCHASES, fit_popular, recommend_popular
from flowshopper_ai.recommenders.usual import FREQUENCY, HALF_LIFE_DAYS, RECENCY, fit_usual, recommend_usual

# Tailles de liste mesurées : 5 = valeur du protocole, 10 pour voir la tendance
KS = (5, 10)

# Demi-vies testées pour la variante récence (en jours)
HALF_LIVES = (7, 15, 30, 60, 90, 180)

REPORTS_DIR = Path(__file__).resolve().parents[1] / "reports"


# --- Les 4 recommandeurs, construits sur le train uniquement ---

def build_recommenders(train: pd.DataFrame, catalog: pd.DataFrame, users: pd.DataFrame, safe: bool) -> dict:
    """Renvoie {nom: recommend(user_id, k)} ; avec `safe`, le filtre de sécurité de chaque villageois est appliqué."""
    prefs = users.set_index("user_id")

    def declared(user_id):
        if not safe or user_id not in prefs.index:
            return [], []
        return prefs.at[user_id, "declared_allergens"], prefs.at[user_id, "declared_diets"]

    recommenders = {}
    for by in (PURCHASES, DISTINCT_VILLAGERS):
        scores = fit_popular(train, by)
        recommenders[f"populaires / {by}"] = lambda u, k, s=scores: recommend_popular(
            s, k, catalog=catalog, declared_allergens=declared(u)[0], declared_diets=declared(u)[1]
        )
    for method in (FREQUENCY, RECENCY):
        scores = fit_usual(train, method)
        recommenders[f"habituels / {method}"] = lambda u, k, s=scores: recommend_usual(
            s, u, k, catalog=catalog, declared_allergens=declared(u)[0], declared_diets=declared(u)[1]
        )
    return recommenders


# --- Comparaison des variantes ---

def compare(train, test, catalog, users) -> pd.DataFrame:
    """Scores des 4 variantes, avec et sans filtre de sécurité, à k = 5 et 10, plus le temps par villageois."""
    rows = []
    for safe in (False, True):
        for name, recommend in build_recommenders(train, catalog, users, safe).items():
            for k in KS:
                start = time.perf_counter()
                scores = evaluate(recommend, train, test, k=k, catalog_size=len(catalog))
                elapsed = time.perf_counter() - start
                rows.append({
                    "variante": name,
                    "filtre": "oui" if safe else "non",
                    "k": k,
                    "precision": scores[f"precision@{k}"],
                    "recall": scores[f"recall@{k}"],
                    "ndcg": scores[f"ndcg@{k}"],
                    "couverture": scores["coverage"],
                    "ms_par_villageois": 1000 * elapsed / scores["n_users"],
                })
    return pd.DataFrame(rows)


# --- Choix de la demi-vie sur une validation (jamais sur le test) ---

def half_life_validation(train: pd.DataFrame, test: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    """NDCG@k de la variante récence pour chaque demi-vie.

    La demi-vie est choisie sur la validation : la dernière commande du train est cachée.
    Le test n'est mesuré qu'à titre de contrôle, après coup.
    """
    fit_part, validation = temporal_split(train, n_test_orders=1)
    rows = []
    for half_life in HALF_LIVES:
        on_validation = fit_usual(fit_part, RECENCY, half_life_days=half_life)
        on_test = fit_usual(train, RECENCY, half_life_days=half_life)
        rows.append({
            "demi_vie_jours": half_life,
            "ndcg_validation": evaluate(lambda u, kk, s=on_validation: recommend_usual(s, u, kk), fit_part, validation, k)[f"ndcg@{k}"],
            "ndcg_test": evaluate(lambda u, kk, s=on_test: recommend_usual(s, u, kk), train, test, k)[f"ndcg@{k}"],
        })
    return pd.DataFrame(rows)


# --- Lancement : python -m scripts.compare_baseline (depuis ai/) ---

def main() -> None:
    catalog, orders, users = load_catalog(), load_orders(), load_users()
    train, test = temporal_split(orders, n_test_orders=1)
    print(f"{test['user_id'].nunique()} villageois évalués, demi-vie retenue : {HALF_LIFE_DAYS:g} jours")

    REPORTS_DIR.mkdir(exist_ok=True)
    comparison = compare(train, test, catalog, users).round(4)
    comparison.to_csv(REPORTS_DIR / "baseline_comparison.csv", index=False)
    print(comparison.to_string(index=False))

    half_lives = half_life_validation(train, test).round(4)
    half_lives.to_csv(REPORTS_DIR / "baseline_half_life.csv", index=False)
    print(half_lives.to_string(index=False))


if __name__ == "__main__":
    main()
