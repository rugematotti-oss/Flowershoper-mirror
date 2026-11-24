# Chargement des CSV fournis et découpage temporel des commandes (P2)

from pathlib import Path

import pandas as pd

from flowshopper_ai.config import DATA_DIR

# Noms des fichiers fournis dans data/raw/
CATALOG_FILE = "flowshopper_catalog.csv"
ORDERS_FILE = "flowshopper_orders.csv"
USERS_FILE = "flowshopper_users.csv"


# --- Chargement ---

def load_catalog(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Charge le catalogue (une ligne par produit FS-xxxx), allergènes et labels en listes."""
    raise NotImplementedError


def load_orders(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Charge l'historique d'achats (une ligne par produit commandé), dates converties."""
    raise NotImplementedError


def load_users(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Charge les villageois V-xxxx avec leurs régimes, allergènes et catégories déclarés."""
    raise NotImplementedError


# --- Découpage temporel ---

def temporal_split(orders: pd.DataFrame, n_test_orders: int = 1) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sépare, pour chaque villageois, ses dernières commandes (test) du reste (train), sans fuite."""
    raise NotImplementedError


def hide_history(orders: pd.DataFrame, villager_ids: list[str], keep_orders: int = 0) -> pd.DataFrame:
    """Simule de nouveaux villageois en ne gardant que leurs `keep_orders` premières commandes."""
    raise NotImplementedError
