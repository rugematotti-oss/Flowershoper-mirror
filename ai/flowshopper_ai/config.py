# Lecture de la configuration depuis les variables d'environnement (aucune valeur en dur)

import os
from pathlib import Path

# Racine du dépôt, utilisée seulement pour les valeurs par défaut en local
REPO_ROOT = Path(__file__).resolve().parents[2]

# Dossier des CSV fournis et dossier des modèles entraînés
DATA_DIR = Path(os.getenv("AI_DATA_DIR", REPO_ROOT / "data" / "raw"))
MODELS_DIR = Path(os.getenv("AI_MODELS_DIR", REPO_ROOT / "ai" / "models"))

# Nombre de produits renvoyés par défaut (listes courtes)
DEFAULT_K = int(os.getenv("AI_DEFAULT_K", "5"))
