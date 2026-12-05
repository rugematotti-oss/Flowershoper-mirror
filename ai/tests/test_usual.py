# Tests de « Vos habituels » (P1)

import pandas as pd
import pytest

from flowshopper_ai.config import DATA_DIR
from flowshopper_ai.recommenders.usual import (
    FREQUENCY,
    RECENCY,
    fit_usual,
    recommend_usual,
    recommend_usual_with_reasons,
)


# Historique de test : V-0001 achetait A il y a longtemps (4 fois), achète B récemment (2 fois)
@pytest.fixture
def orders():
    rows = [
        # (order_id, user_id, order_number, order_date, product_id)
        ("O-1", "V-0001", 1, "2026-01-01", "FS-000A"),
        ("O-2", "V-0001", 2, "2026-01-08", "FS-000A"),
        ("O-3", "V-0001", 3, "2026-01-15", "FS-000A"),
        ("O-4", "V-0001", 4, "2026-01-22", "FS-000A"),
        ("O-5", "V-0001", 5, "2026-06-01", "FS-000B"),
        ("O-6", "V-0001", 6, "2026-06-08", "FS-000B"),
        ("O-6", "V-0001", 6, "2026-06-08", "FS-000C"),
        ("O-7", "V-0002", 1, "2026-03-01", "FS-000C"),
    ]
    df = pd.DataFrame(rows, columns=["order_id", "user_id", "order_number", "order_date", "product_id"])
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["quantity"] = 1
    return df


@pytest.fixture
def catalog():
    return pd.DataFrame(
        [
            {"id": "FS-000A", "category": "Food", "allergens": ["gluten"], "labels": []},
            {"id": "FS-000B", "category": "Food", "allergens": ["milk"], "labels": []},
            {"id": "FS-000C", "category": "Food", "allergens": [], "labels": []},
        ]
    )


# --- Les deux variantes ---

# Fréquence seule : le produit acheté le plus souvent passe devant
def test_frequency_ranks_most_bought_first(orders):
    assert recommend_usual(fit_usual(orders, FREQUENCY), "V-0001") == ["FS-000A", "FS-000B", "FS-000C"]


# Fréquence + récence : ce qui est acheté en ce moment passe devant ce qui était acheté avant
def test_recency_favours_recent_purchases(orders):
    assert recommend_usual(fit_usual(orders, RECENCY), "V-0001")[0] == "FS-000B"


# Une demi-vie très longue revient à la fréquence seule
def test_long_half_life_behaves_like_frequency(orders):
    ranked = recommend_usual(fit_usual(orders, RECENCY, half_life_days=1e9), "V-0001")
    assert ranked == recommend_usual(fit_usual(orders, FREQUENCY), "V-0001")


def test_unknown_variant_is_explicit(orders):
    with pytest.raises(ValueError, match="Variante inconnue"):
        fit_usual(orders, method="bells")


# --- Recommandation ---

# Chaque villageois n'a que ses propres produits
def test_each_villager_gets_own_products(orders):
    assert recommend_usual(fit_usual(orders), "V-0002") == ["FS-000C"]


# Sans historique, liste vide : l'appelant bascule sur le cold start
def test_villager_without_history_gets_empty_list(orders):
    assert recommend_usual(fit_usual(orders), "V-9999") == []
    assert recommend_usual_with_reasons(fit_usual(orders), "V-9999") == []


# Le filtre de sécurité est appliqué : allergène déclaré et champ vide exclus
def test_safety_filter_is_applied(orders, catalog):
    scores = fit_usual(orders)
    assert recommend_usual(scores, "V-0001", catalog=catalog, declared_allergens=["gluten"]) == ["FS-000B"]


def test_catalog_is_required_to_filter(orders):
    with pytest.raises(ValueError, match="catalogue"):
        recommend_usual(fit_usual(orders), "V-0001", declared_allergens=["milk"])


# --- Raisons ---

def test_reasons_count_last_orders(orders):
    items = recommend_usual_with_reasons(fit_usual(orders, last_orders=2), "V-0001", k=3)
    reasons = {item["product_id"]: item["reason"] for item in items}
    assert reasons["FS-000B"] == "Dans toutes vos 2 dernières commandes"
    assert reasons["FS-000C"] == "Dans 1 de vos 2 dernières commandes"
    assert reasons["FS-000A"] == "Vous l'avez déjà acheté 4 fois"
    assert items[0]["score"] == 4.0


def test_reason_when_bought_in_every_order(orders):
    items = recommend_usual_with_reasons(fit_usual(orders), "V-0002")
    assert items[0]["reason"] == "Dans votre dernière commande"


# --- Sur les vraies données ---

# Chaque liste est courte, sans doublon, et ne contient que des produits déjà achetés par le villageois
def test_real_data_short_and_own_history():
    orders = pd.read_csv(DATA_DIR / "flowshopper_orders.csv", parse_dates=["order_date"])
    for method in (FREQUENCY, RECENCY):
        scores = fit_usual(orders, method)
        for villager_id in ("V-0001", "V-0500", "V-1000"):
            top = recommend_usual(scores, villager_id, k=5)
            bought = set(orders.loc[orders["user_id"] == villager_id, "product_id"])
            assert len(top) == len(set(top)) <= 5
            assert set(top) <= bought
