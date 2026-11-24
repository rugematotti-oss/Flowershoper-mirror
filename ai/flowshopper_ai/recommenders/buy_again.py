# « N'oubliez pas… » : classification binaire « dans la prochaine commande ? » (P2)

import pandas as pd


def build_features(orders: pd.DataFrame) -> pd.DataFrame:
    """Construit les variables (nb d'achats, jours depuis le dernier, régularité…) sans fuite."""
    raise NotImplementedError


def train_buy_again(features: pd.DataFrame, model_name: str = "logistic_regression"):
    """Entraîne un classifieur (régression logistique, forêt aléatoire ou gradient boosting)."""
    raise NotImplementedError


def recommend_buy_again(model, features: pd.DataFrame, villager_id: str, k: int = 5, threshold: float = 0.5) -> list[str]:
    """Renvoie au plus k produits au-dessus du seuil de confiance (liste vide si aucun)."""
    raise NotImplementedError
