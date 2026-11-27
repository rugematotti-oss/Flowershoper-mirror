# Entraîne toutes les fonctions et écrit les modèles dans ai/models/ (lancé avant l'API)

from flowshopper_ai.config import DATA_DIR, MODELS_DIR
from flowshopper_ai.data import load_orders
from flowshopper_ai.recommenders import buy_again as ba


# Étapes d'entraînement, une par fonction (à compléter par chaque responsable)
def train_popular_and_usual() -> None:
    """Baseline : scores de popularité et d'habitude (P1)."""
    raise NotImplementedError


def train_buy_again() -> None:
    """Classifieur « N'oubliez pas… » (P2)."""
    orders = load_orders()
    features = ba.build_features(orders)  # tout l'historique : le découpage train/test ne sert qu'à mesurer
    model = ba.train_buy_again(features, ba.DEFAULT_MODEL_NAME)
    path = MODELS_DIR / ba.MODEL_FILENAME
    ba.save_buy_again_model(model, path)
    print(f"- buy_again : {ba.DEFAULT_MODEL_NAME} entraîné sur {len(features)} lignes -> {path}")


def train_similar() -> None:
    """Matrices de similarité de contenu (P3)."""
    raise NotImplementedError


def train_for_you() -> None:
    """Modèle collaboratif de l'hybride (P3)."""
    raise NotImplementedError


# Lance toutes les étapes dans l'ordre
def main() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Données : {DATA_DIR}")
    print(f"Modèles : {MODELS_DIR}")
    for step in (train_popular_and_usual, train_buy_again, train_similar, train_for_you):
        try:
            step()
        except NotImplementedError:
            print(f"- {step.__name__} : pas encore implémenté, ignoré")


if __name__ == "__main__":
    main()