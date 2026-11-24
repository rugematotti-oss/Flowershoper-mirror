# Lecture de la configuration depuis les variables d'environnement (aucune valeur en dur)

import os
from pathlib import Path

from dotenv import load_dotenv

# Racine du dépôt : les chemins relatifs du .env sont lus depuis ici
REPO_ROOT = Path(__file__).resolve().parents[2]

# Charge le .env racine s'il existe (en Docker, les variables viennent de docker-compose)
load_dotenv(REPO_ROOT / ".env")


def _path(name: str, default: str) -> Path:
    """Chemin lu dans l'environnement, relatif à la racine du dépôt s'il n'est pas absolu."""
    value = Path(os.getenv(name, default))
    return value if value.is_absolute() else REPO_ROOT / value


# Dossier des CSV fournis et dossier des modèles entraînés
DATA_DIR = _path("AI_DATA_DIR", "data/raw")
MODELS_DIR = _path("AI_MODELS_DIR", "ai/models")

# Nombre de produits renvoyés par défaut (listes courtes)
DEFAULT_K = int(os.getenv("AI_DEFAULT_K", "5"))
