# Simulateur de trafic : rejoue des sessions de villageois et envoie des événements « simulés » au serveur (P1)

import argparse
import os
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent


# --- Configuration ---

def parse_args() -> argparse.Namespace:
    """Lit les options de la ligne de commande (valeurs par défaut depuis l'environnement)."""
    parser = argparse.ArgumentParser(description="Simulateur de trafic Flowshopper")
    parser.add_argument("--server-url", default=os.getenv("SIMULATOR_SERVER_URL", "http://localhost:3000"))
    parser.add_argument("--profiles", default=HERE / "profiles.yaml", type=Path)
    parser.add_argument("--sessions", default=int(os.getenv("SIMULATOR_SESSIONS", "10")), type=int)
    parser.add_argument("--dry-run", action="store_true", help="affiche les événements sans les envoyer")
    return parser.parse_args()


def load_profiles(path: Path) -> list[dict]:
    """Charge les profils de faux villageois depuis profiles.yaml."""
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)["profiles"]


# --- Génération des sessions (à implémenter) ---

def build_session(profile: dict, history) -> list[dict]:
    """Construit une session d'événements au format du contrat, à partir de l'historique du villageois."""
    raise NotImplementedError


def send_batch(server_url: str, events: list[dict]) -> None:
    """Envoie un lot d'événements au serveur, tous marqués « simulated: true »."""
    raise NotImplementedError


# --- Point d'entrée ---

def main() -> None:
    args = parse_args()
    profiles = load_profiles(args.profiles)
    print(f"{len(profiles)} profils chargés, cible : {args.server_url}")
    for profile in profiles:
        print(f"- {profile['name']} : {len(profile['villager_ids'])} villageois")
    print("Génération des sessions : pas encore implémentée.")


if __name__ == "__main__":
    main()
