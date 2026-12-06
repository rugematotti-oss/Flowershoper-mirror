# Simulateur de trafic : rejoue des sessions de villageois et envoie des événements « simulés » au serveur (P1)

import argparse
import csv
import json
import os
import random
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml
from jsonschema import Draft202012Validator, FormatChecker

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
SCHEMA_PATH = REPO_ROOT / "contract" / "events.schema.json"

# Route du serveur Web qui reçoit les lots (CONTRACT.md, section 4) et taille maximale d'un lot (schéma)
EVENTS_PATH = "/api/events"
MAX_BATCH = 50

# Fonctions de recommandation montrées dans les cartes de suggestion
HISTORY_FEATURES = ("usual", "buy-again", "for-you", "popular")
NEWCOMER_FEATURES = ("cold-start", "popular")

# Nombre de produits populaires proposés à un nouveau villageois
POPULAR_POOL = 30


# --- Configuration ---

def parse_args(argv=None) -> argparse.Namespace:
    """Lit les options de la ligne de commande (valeurs par défaut depuis l'environnement)."""
    parser = argparse.ArgumentParser(description="Simulateur de trafic Flowshopper")
    parser.add_argument("--server-url", default=os.getenv("SIMULATOR_SERVER_URL", "http://localhost:3000"))
    parser.add_argument("--profiles", default=HERE / "profiles.yaml", type=Path)
    parser.add_argument("--data-dir", default=REPO_ROOT / os.getenv("DATA_DIR", "data/raw"), type=Path)
    parser.add_argument("--sessions", default=int(os.getenv("SIMULATOR_SESSIONS", "10")), type=int)
    parser.add_argument("--seed", default=None, type=int, help="graine pour rejouer exactement les mêmes sessions")
    parser.add_argument("--dry-run", action="store_true", help="affiche les événements sans les envoyer")
    return parser.parse_args(argv)


def load_profiles(path: Path) -> list[dict]:
    """Charge les profils de faux villageois depuis profiles.yaml."""
    with open(path, encoding="utf-8") as f:
        profiles = yaml.safe_load(f)["profiles"]
    if not profiles:
        raise ValueError(f"Aucun profil dans {path}")
    return profiles


# --- Données de l'historique ---

def load_history(data_dir: Path, villager_ids: set[str]) -> dict[str, list[list[tuple[str, int]]]]:
    """Commandes passées des villageois demandés : {villageois: [[(produit, quantité), ...], ...]}, dans l'ordre."""
    orders = defaultdict(lambda: defaultdict(list))
    with open(data_dir / "flowshopper_orders.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["user_id"] in villager_ids:
                orders[row["user_id"]][int(row["order_number"])].append((row["product_id"], int(row["quantity"])))
    return {v: [by_number[n] for n in sorted(by_number)] for v, by_number in orders.items()}


def load_popular(data_dir: Path, n: int = POPULAR_POOL) -> list[str]:
    """Les n produits les plus commandés de l'île, pour les nouveaux villageois."""
    counts = Counter()
    with open(data_dir / "flowshopper_orders.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            counts[row["product_id"]] += 1
    return [product_id for product_id, _ in counts.most_common(n)]


def load_product_names(data_dir: Path) -> dict[str, str]:
    """Nom de chaque produit, pour fabriquer des recherches réalistes."""
    with open(data_dir / "flowshopper_catalog.csv", encoding="utf-8") as f:
        return {row["id"]: row["name"] for row in csv.DictReader(f)}


def search_query(product_name: str) -> str:
    """Recherche qu'un villageois taperait : le nom du produit sans la marque ni la taille (2 mots)."""
    words = [w for w in product_name.split() if w.isalpha()]
    return " ".join(words[-3:-1] if len(words) >= 3 else words).lower() or product_name.lower()


# --- Construction d'une session ---

def make_event(name: str, payload: dict, consent: str, villager_id: str, session_id: str, at: datetime) -> dict:
    """Un événement au format de contract/events.schema.json, toujours marqué simulé."""
    return {
        "event_id": str(uuid.uuid4()),
        "name": name,
        "villager_id": villager_id,
        "session_id": session_id,
        "occurred_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "consent": consent,
        "simulated": True,
        "payload": payload,
    }


def build_session(
    profile: dict,
    villager_id: str,
    history: list[list[tuple[str, int]]],
    popular: list[str],
    product_names: dict[str, str],
    rng: random.Random,
    start: datetime,
) -> list[dict]:
    """Construit une session d'événements au format du contrat, à partir de l'historique du villageois.

    Avec un historique, on rejoue une de ses commandes passées ; sans historique (nouveau villageois),
    il parcourt les produits populaires. Les événements dont le consentement manque sont retirés.
    """
    session_id = f"sim-{uuid.uuid4().hex[:12]}"
    clock = [start]
    events = []

    def emit(name, payload, consent):
        clock[0] += timedelta(seconds=rng.uniform(2, 20))
        events.append(make_event(name, payload, consent, villager_id, session_id, clock[0]))

    budget = int(profile.get("actions_per_session", 5))

    # Nouveau villageois : quelques produits populaires, sans panier habituel
    if not history:
        products = [(p, 1) for p in rng.sample(popular, min(budget, len(popular)))]
        features = NEWCOMER_FEATURES
    else:
        products = list(rng.choice(history))
        rng.shuffle(products)
        products = products[:budget]
        features = HISTORY_FEATURES

        # Refaire le panier habituel : une action, tous les produits ajoutés d'un coup
        if rng.random() < profile.get("redoes_usual_cart", 0):
            emit("feature_used", {"feature_name": "redo_usual_cart"}, "analytics")
            for product_id, quantity in products:
                emit("cart_item_added", {"product_id": product_id, "quantity": quantity, "source": "usual_cart"}, "personalization")
            return _with_consents(events, profile)

    # Un produit à la fois : suggestion suivie, suggestion ignorée, recherche ou catalogue
    for position, (product_id, quantity) in enumerate(products):
        feature = rng.choice(features)
        if rng.random() < profile.get("follows_suggestions", 0):
            suggestion = {"feature": feature, "product_id": product_id, "position": position}
            emit("suggestion_shown", suggestion, "personalization")
            emit("suggestion_clicked", suggestion, "personalization")
            emit("suggestion_added_to_cart", {"feature": feature, "product_id": product_id}, "personalization")
            emit("cart_item_added", {"product_id": product_id, "quantity": quantity, "source": "suggestion"}, "personalization")
            continue
        if rng.random() < profile.get("dismisses_suggestions", 0):
            emit("suggestion_shown", {"feature": feature, "product_id": product_id, "position": position}, "personalization")
            emit("suggestion_dismissed", {"feature": feature, "product_id": product_id}, "personalization")
        if rng.random() < profile.get("uses_search", 0):
            emit("feature_used", {"feature_name": "search"}, "analytics")
            emit("search_performed", {"query": search_query(product_names.get(product_id, product_id)), "result_count": rng.randint(1, 20)}, "personalization")
            source = "search"
        else:
            source = "catalog"
        emit("product_viewed", {"product_id": product_id}, "personalization")
        emit("cart_item_added", {"product_id": product_id, "quantity": quantity, "source": source}, "personalization")

    return _with_consents(events, profile)


def _with_consents(events: list[dict], profile: dict) -> list[dict]:
    """Retire les événements dont le consentement n'a pas été donné (comme le ferait le site)."""
    consents = profile.get("consents", {"personalization": True, "analytics": True})
    return [e for e in events if consents.get(e["consent"], False)]


# --- Validation et envoi ---

def load_validator(schema_path: Path = SCHEMA_PATH) -> Draft202012Validator:
    """Validateur du contrat : un lot invalide n'est jamais envoyé."""
    with open(schema_path, encoding="utf-8") as f:
        return Draft202012Validator(json.load(f), format_checker=FormatChecker())


def batches(events: list[dict], size: int = MAX_BATCH):
    """Découpe les événements en lots de `size` au plus."""
    for start in range(0, len(events), size):
        yield events[start : start + size]


def send_batch(server_url: str, events: list[dict], validator: Draft202012Validator | None = None, post=requests.post) -> bool:
    """Envoie un lot d'événements au serveur, tous marqués « simulated: true ».

    Renvoie False, avec la raison affichée, si le lot ne respecte pas le contrat ou si l'envoi échoue.
    """
    body = {"events": events}
    if validator is not None:
        errors = sorted(validator.iter_errors(body), key=lambda e: list(e.path))
        if errors:
            print(f"Lot refusé avant envoi (contrat) : {errors[0].message}")
            return False
    try:
        response = post(server_url.rstrip("/") + EVENTS_PATH, json=body, timeout=5)
        response.raise_for_status()
        return True
    except requests.RequestException as error:
        print(f"Envoi échoué vers {server_url}{EVENTS_PATH} : {error}")
        return False


# --- Simulation complète ---

def simulate(profiles, history, popular, product_names, n_sessions: int, rng: random.Random, now: datetime | None = None) -> list[list[dict]]:
    """Construit `n_sessions` sessions, en tournant sur les profils et en tirant un villageois de chaque profil."""
    now = now or datetime.now(timezone.utc)
    sessions = []
    for i in range(n_sessions):
        profile = profiles[i % len(profiles)]
        villager_id = rng.choice(profile["villager_ids"])
        start = now + timedelta(minutes=i)
        sessions.append(build_session(profile, villager_id, history.get(villager_id, []), popular, product_names, rng, start))
    return sessions


def run(args: argparse.Namespace, post=requests.post) -> dict:
    """Charge les données, simule les sessions puis les envoie (ou les affiche en --dry-run)."""
    rng = random.Random(args.seed)
    profiles = load_profiles(args.profiles)
    villager_ids = {v for p in profiles for v in p["villager_ids"]}
    history = load_history(args.data_dir, villager_ids)
    popular = load_popular(args.data_dir)
    product_names = load_product_names(args.data_dir)
    validator = load_validator()

    sessions = simulate(profiles, history, popular, product_names, args.sessions, rng)
    events = [event for session in sessions for event in session]
    stats = {"sessions": len(sessions), "events": len(events), "batches_sent": 0, "batches_failed": 0}

    for batch in batches(events):
        if args.dry_run:
            for event in batch:
                print(json.dumps(event, ensure_ascii=False))
            continue
        if send_batch(args.server_url, batch, validator, post=post):
            stats["batches_sent"] += 1
        else:
            stats["batches_failed"] += 1
    return stats


# --- Point d'entrée ---

def main(argv=None) -> None:
    args = parse_args(argv)
    stats = run(args)
    mode = "affichés (dry-run)" if args.dry_run else f"envoyés à {args.server_url}{EVENTS_PATH}"
    print(f"{stats['sessions']} sessions, {stats['events']} événements {mode}", end="")
    print("" if args.dry_run else f" : {stats['batches_sent']} lots réussis, {stats['batches_failed']} échoués")


if __name__ == "__main__":
    main()
