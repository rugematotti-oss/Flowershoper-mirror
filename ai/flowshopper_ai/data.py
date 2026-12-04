# Chargement des CSV fournis et découpage temporel des commandes (P2)

from pathlib import Path

import pandas as pd

from flowshopper_ai.config import DATA_DIR

# Noms des fichiers fournis dans data/raw/
CATALOG_FILE = "flowshopper_catalog.csv"
ORDERS_FILE = "flowshopper_orders.csv"
USERS_FILE = "flowshopper_users.csv"

# Séparateur des listes dans les CSV (allergens, labels, diets...). À vérifier.
LIST_SEP = "|"

def _to_list(series: pd.Series) -> pd.Series:
    """'gluten,milk' -> ['gluten', 'milk'] ; champ vide -> []."""
    return series.fillna("").astype(str).apply(
        lambda s: [x.strip() for x in s.split(LIST_SEP) if x.strip()]
    )


# --- Chargement ---

def load_catalog(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Charge le catalogue (une ligne par produit FS-xxxx), allergènes et labels en listes."""
    df = pd.read_csv(Path(data_dir) / CATALOG_FILE, keep_default_na=False)
    df["allergens"] = _to_list(df["allergens"])
    df["labels"] = _to_list(df["labels"])
    return df


def load_orders(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Charge l'historique d'achats (une ligne par produit commandé), dates converties."""
    df = pd.read_csv(Path(data_dir) / ORDERS_FILE, parse_dates=["order_date"])
    return df.sort_values(["user_id", "order_number", "product_id"]).reset_index(drop=True) 


def load_users(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Charge les villageois V-xxxx avec leurs régimes, allergènes et catégories déclarés."""
    df = pd.read_csv(Path(data_dir) / USERS_FILE, keep_default_na=False)
    for col in ("declared_diets", "declared_allergens", "favorite_categories"):
        df[col] = _to_list(df[col])
    return df


# --- Découpage temporel ---

def temporal_split(orders: pd.DataFrame, n_test_orders: int = 1) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sépare, pour chaque villageois, ses dernières commandes (test) du reste (train), sans fuite."""
    per_order = orders[["user_id", "order_id", "order_number"]].drop_duplicates()

    # rang en partant de la fin : 1 = commande la plus récente du villageois
    rank_from_end = per_order.groupby("user_id")["order_number"].rank(
        method="first", ascending=False
    )
    n_orders = per_order.groupby("user_id")["order_id"].transform("count")

    # on ne garde que les villageois avec plus de commandes que n_test_orders
    eligible = per_order[n_orders > n_test_orders]
    test_ids = set(eligible.loc[rank_from_end[eligible.index] <= n_test_orders, "order_id"])
    eligible_users = set(eligible["user_id"])

    in_scope = orders[orders["user_id"].isin(eligible_users)]
    test = in_scope[in_scope["order_id"].isin(test_ids)]
    train = in_scope[~in_scope["order_id"].isin(test_ids)]
    return train.reset_index(drop=True), test.reset_index(drop=True)


def hide_history(orders: pd.DataFrame, villager_ids: list[str], keep_orders: int = 0) -> pd.DataFrame:
    """Simule de nouveaux villageois en ne gardant que leurs `keep_orders` premières commandes."""
    hidden = orders["user_id"].isin(villager_ids) & (orders["order_number"] > keep_orders)
    return orders[~hidden].reset_index(drop=True)
