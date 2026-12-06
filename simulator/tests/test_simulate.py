# Tests du simulateur : format du contrat, marque « simulé », consentements, lots et envoi
import random
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import simulate  # noqa: E402

NOW = datetime(2026, 12, 3, 18, 0, tzinfo=timezone.utc)
HISTORY = [[("FS-0001", 2), ("FS-0002", 1), ("FS-0003", 1)], [("FS-0004", 1), ("FS-0001", 1)]]
POPULAR = ["FS-0010", "FS-0011", "FS-0012", "FS-0013"]
NAMES = {"FS-0001": "Isle Farm Whole Milk 1 L", "FS-0003": "Nook Bakery Rye Bread 500 g"}
ALL_IN = {"actions_per_session": 10, "follows_suggestions": 0.3, "dismisses_suggestions": 0.3,
          "uses_search": 0.5, "redoes_usual_cart": 0.0, "consents": {"personalization": True, "analytics": True}}


@pytest.fixture(scope="module")
def validator():
    return simulate.load_validator()


def session(profile=ALL_IN, history=HISTORY, seed=0):
    return simulate.build_session(profile, "V-0001", history, POPULAR, NAMES, random.Random(seed), NOW)


# Chaque événement respecte contract/events.schema.json et est marqué simulé
@pytest.mark.parametrize("seed", range(20))
def test_events_match_contract(validator, seed):
    events = session(seed=seed)
    assert events
    assert not list(validator.iter_errors({"events": events}))
    assert all(e["simulated"] is True for e in events)
    assert len({e["session_id"] for e in events}) == 1


# Les produits de la session viennent d'une commande passée du villageois
def test_replays_a_past_order():
    added = {e["payload"]["product_id"] for e in session() if e["name"] == "cart_item_added"}
    assert added and any(added <= {p for p, _ in order} for order in HISTORY)


# Les horodatages sont croissants dans une session
def test_timestamps_increase():
    times = [e["occurred_at"] for e in session()]
    assert times == sorted(times)


# Un villageois sans historique parcourt les produits populaires avec la fonction cold-start
def test_newcomer_browses_popular(validator):
    events = session(history=[], seed=3)
    assert not list(validator.iter_errors({"events": events}))
    products = {e["payload"]["product_id"] for e in events if "product_id" in e["payload"]}
    assert products <= set(POPULAR)
    features = {e["payload"]["feature"] for e in events if "feature" in e["payload"]}
    assert features <= {"cold-start", "popular"}


# Refaire le panier habituel ajoute toute la commande et trace la fonction utilisée
def test_redo_usual_cart():
    events = session({**ALL_IN, "redoes_usual_cart": 1.0})
    assert events[0]["name"] == "feature_used" and events[0]["payload"]["feature_name"] == "redo_usual_cart"
    assert all(e["payload"]["source"] == "usual_cart" for e in events[1:])


# Un consentement refusé : aucun événement de ce type ne part
@pytest.mark.parametrize("refused", ["personalization", "analytics"])
def test_refused_consent_is_respected(refused):
    consents = {"personalization": True, "analytics": True, refused: False}
    for seed in range(10):
        events = session({**ALL_IN, "uses_search": 1.0, "consents": consents}, seed=seed)
        assert all(e["consent"] != refused for e in events)


# Le budget d'actions limite le nombre de produits manipulés
def test_actions_budget():
    events = session({**ALL_IN, "actions_per_session": 1})
    assert sum(e["name"] == "cart_item_added" for e in events) == 1


# Même graine, mêmes sessions (hors identifiants aléatoires)
def test_seed_is_reproducible():
    strip = lambda evs: [(e["name"], e["payload"], e["occurred_at"]) for e in evs]  # noqa: E731
    run = lambda: simulate.simulate([ALL_IN | {"villager_ids": ["V-0001", "V-1001"]}], {"V-0001": HISTORY}, POPULAR, NAMES, 5, random.Random(7), NOW)  # noqa: E731
    assert [strip(s) for s in run()] == [strip(s) for s in run()]


# Les lots ne dépassent jamais 50 événements (limite du contrat)
def test_batches_respect_limit():
    sizes = [len(b) for b in simulate.batches(list(range(120)))]
    assert sizes == [50, 50, 20]


class FakeResponse:
    def __init__(self, status):
        self.status = status

    def raise_for_status(self):
        if self.status >= 400:
            raise requests.HTTPError(f"{self.status}")


# Envoi : POST sur /api/events avec le corps {"events": [...]}
def test_send_batch_posts_events(validator):
    calls = []
    events = session()[:5]
    ok = simulate.send_batch("http://server:3000/", events, validator,
                             post=lambda url, json, timeout: calls.append((url, json)) or FakeResponse(202))
    assert ok and calls == [("http://server:3000/api/events", {"events": events})]


# Un serveur en erreur ou injoignable ne fait pas planter le simulateur
def test_send_batch_reports_failures():
    def down(url, json, timeout):
        raise requests.ConnectionError("refused")
    assert simulate.send_batch("http://x", session()[:2], post=lambda url, json, timeout: FakeResponse(500)) is False
    assert simulate.send_batch("http://x", session()[:2], post=down) is False


# Un lot hors contrat n'est jamais envoyé
def test_invalid_batch_is_not_sent(validator):
    bad = session()[:1]
    bad[0]["simulated"] = "yes"
    called = []
    assert simulate.send_batch("http://x", bad, validator, post=lambda *a, **k: called.append(1)) is False
    assert not called


# Les profils fournis sont complets et utilisent des identifiants valides
def test_profiles_file_is_valid():
    profiles = simulate.load_profiles(simulate.HERE / "profiles.yaml")
    for p in profiles:
        assert p["villager_ids"] and all(v.startswith("V-") for v in p["villager_ids"])
        for key in ("follows_suggestions", "dismisses_suggestions", "uses_search", "redoes_usual_cart"):
            assert 0 <= p[key] <= 1


# Bout en bout sur les vraies données en dry-run (ignoré si les CSV sont absents)
@pytest.mark.skipif(not (simulate.REPO_ROOT / "data/raw/flowshopper_orders.csv").exists(), reason="données absentes")
def test_dry_run_on_real_data(capsys):
    stats = simulate.run(simulate.parse_args(["--dry-run", "--sessions", "7", "--seed", "1"]))
    assert stats["sessions"] == 7 and stats["events"] > 0 and stats["batches_sent"] == 0
    assert capsys.readouterr().out.count('"simulated": true') == stats["events"]
