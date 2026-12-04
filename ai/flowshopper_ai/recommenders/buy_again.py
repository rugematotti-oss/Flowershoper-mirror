''' N'oubliez pas… » : classification binaire « dans la prochaine commande ? '''

import numpy as np
import pandas as pd
import joblib

from pathlib import Path
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "n_purchases",         # nb de commandes précédentes contenant le produit
    "share_all",           # part des commandes précédentes contenant le produit
    "share_last5",         # idem sur les 5 dernières commandes
    "orders_since_last",   # nb de commandes depuis le dernier achat (0 = commande précédente)
    "mean_gap",            # écart moyen (en commandes) entre deux achats : la régularité
    "due_ratio",           # orders_since_last / mean_gap : > 1 = le produit est « en retard »
    "n_history_orders",    # taille de l'historique du villageois
    "avg_basket",          # taille moyenne de ses commandes précédentes
]
DEFAULT_THRESHOLD = 0.7  # choisi sur validation, voir scripts/threshold_buy_again.py


def build_features(orders: pd.DataFrame, with_labels: bool = True) -> pd.DataFrame:
    """Construit les variables sans fuite : pour une commande cible t, seules les commandes < t sont utilisées.

    with_labels=True  : une ligne par (villageois, produit déjà acheté, commande cible) + colonne `label`.
    with_labels=False : une ligne par (villageois, produit) à la fin de l'historique, sans label.
    """
    frames = [
        _user_features(user_id, g, with_labels)
        for user_id, g in orders.groupby("user_id", sort=False)
    ]
    frames = [f for f in frames if len(f)]
    columns = ["user_id", "product_id"] + FEATURE_COLUMNS + (["label"] if with_labels else [])
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=columns)


def _user_features(user_id: str, g: pd.DataFrame, with_labels: bool) -> pd.DataFrame:
    order_nums = np.sort(g["order_number"].unique())
    n_orders = len(order_nums)
    products = g["product_id"].unique()

    # B[i, j] = 1 si le produit j est dans la i-ème commande du villageois
    o_idx = np.searchsorted(order_nums, g["order_number"].to_numpy())
    p_idx = pd.Index(products).get_indexer(g["product_id"])
    B = np.zeros((n_orders, len(products)), dtype=np.int32)
    B[o_idx, p_idx] = 1

    zeros = np.zeros((1, B.shape[1]), dtype=np.int32)
    # Cpad[t] = nb d'achats dans les commandes d'indice < t
    Cpad = np.vstack([zeros, np.cumsum(B, axis=0)])
    # Lpad[t] = (indice + 1) de la dernière commande < t contenant le produit (0 = jamais)
    Lpad = np.vstack([zeros, np.maximum.accumulate(B * np.arange(1, n_orders + 1)[:, None], axis=0)])
    first = np.argmax(B, axis=0)       # indice de la 1re commande contenant le produit
    basket = B.sum(axis=1)

    targets = range(1, n_orders) if with_labels else [n_orders]
    frames = []
    for t in targets:
        cnt = Cpad[t]
        mask = cnt > 0                 # candidats : produits déjà achetés avant t
        if not mask.any():
            continue
        n = cnt[mask]
        last = Lpad[t][mask]
        since = t - last
        gap = np.where(n > 1, (last - 1 - first[mask]) / np.maximum(n - 1, 1), t)
        recent_len = min(t, 5)

        df = pd.DataFrame({
            "user_id": user_id,
            "product_id": products[mask],
            "n_purchases": n,
            "share_all": n / t,
            "share_last5": (Cpad[t][mask] - Cpad[max(t - 5, 0)][mask]) / recent_len,
            "orders_since_last": since,
            "mean_gap": gap,
            "due_ratio": since / np.maximum(gap, 1.0),
            "n_history_orders": t,
            "avg_basket": basket[:t].mean(),
        })
        if with_labels:
            df["label"] = B[t][mask]
        frames.append(df)

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


MODEL_NAMES = ("logistic_regression", "random_forest", "gradient_boosting")


def train_buy_again(features: pd.DataFrame, model_name: str = "logistic_regression", random_state: int = 42):
    """Entraîne un classifieur (régression logistique, forêt aléatoire ou gradient boosting)."""
    if model_name == "logistic_regression":
        model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    elif model_name == "random_forest":
        model = RandomForestClassifier(
            n_estimators=100, max_depth=12, min_samples_leaf=50,
            max_samples=0.3, n_jobs=-1, random_state=random_state,
        )
    elif model_name == "gradient_boosting":
        model = HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.1, max_depth=6, random_state=random_state,
        )
    else:
        raise ValueError(f"Modèle inconnu : {model_name!r}. Choix possibles : {MODEL_NAMES}")

    model.fit(features[FEATURE_COLUMNS], features["label"])
    return model


def rank_candidates(rows: pd.DataFrame) -> pd.DataFrame:
    """Classe les candidats par score décroissant. Les égalités sont départagées de façon
    déterministe (récence, nombre d'achats, identifiant produit) : le résultat ne dépend plus
    de l'ordre des lignes."""
    return rows.sort_values(
        ["score", "share_last5", "n_purchases", "product_id"],
        ascending=[False, False, False, True],
    )


def recommend_buy_again(model, features, villager_id, k=5, threshold=DEFAULT_THRESHOLD) -> list[str]:
    """Renvoie au plus k produits au-dessus du seuil de confiance (liste vide si aucun).

    `features` vient de build_features(historique, with_labels=False).
    """
    rows = features[features["user_id"] == villager_id]
    if rows.empty:
        return []  # villageois sans historique : c'est le travail du cold start
    scores = model.predict_proba(rows[FEATURE_COLUMNS])[:, 1]
    rows = rank_candidates(rows.assign(score=scores))
    rows = rows[rows["score"] >= threshold]
    return rows["product_id"].head(k).tolist()


MODEL_FILENAME = "buy_again.joblib"
DEFAULT_MODEL_NAME = "gradient_boosting"  # retenu après comparaison, voir docs/AI_APPROACHES.md


def save_buy_again_model(model, path, model_name: str = DEFAULT_MODEL_NAME, threshold: float = DEFAULT_THRESHOLD) -> None:
    """Sauvegarde le modèle avec ce qu'il faut pour l'utiliser correctement (seuil, colonnes)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": model, "model_name": model_name, "threshold": threshold, "feature_columns": FEATURE_COLUMNS},
        path,
    )


def load_buy_again_model(path) -> dict:
    """Charge le modèle sauvegardé. Échoue avec un message explicite si le fichier manque ou est périmé."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Modèle « N'oubliez pas… » introuvable : {path}. Lance `python -m scripts.train_all` depuis ai/."
        )
    bundle = joblib.load(path)
    if bundle["feature_columns"] != FEATURE_COLUMNS:
        raise ValueError("Le modèle a été entraîné avec d'autres variables : relance `python -m scripts.train_all`.")
    return bundle