# Tests de « Populaires sur l'île » (P1)

import pandas as pd
import pytest

from flowshopper_ai.config import DATA_DIR
from flowshopper_ai.recommenders import popular
from flowshopper_ai.recommenders.popular import (
    DISTINCT_VILLAGERS,
    PURCHASES,
    fit_popular,
    recommend_popular,
    recommend_popular_with_reasons,
)


# Historique de test : A est acheté souvent par un seul villageois, B par trois villageois
@pytest.fixture
def orders():
    rows = [
        # (order_id, user_id, product_id, quantity)
        ("O-1", "V-0001", "FS-000A", 6),
        ("O-2", "V-0001", "FS-000A", 1),
        ("O-3", "V-0001", "FS-000A", 1),
        ("O-4", "V-0001", "FS-000A", 1),
        ("O-5", "V-0002", "FS-000B", 1),
        ("O-6", "V-0003", "FS-000B", 1),
        ("O-7", "V-0004", "FS-000B", 1),
        ("O-7", "V-0004", "FS-000C", 1),
    ]
    return pd.DataFrame(rows, columns=["order_id", "user_id", "product_id", "quantity"])


@pytest.fixture
def catalog():
    return pd.DataFrame(
        [
            {"id": "FS-000A", "category": "Food", "subcategory": "Bakery", "allergens": ["gluten"], "labels": []},
            {"id": "FS-000B", "category": "Food", "subcategory": "Dairy & Eggs", "allergens": ["milk"], "labels": []},
            {"id": "FS-000C", "category": "Food", "subcategory": "Bakery", "allergens": ["eggs"], "labels": []},
        ]
    )


# --- Les deux variantes ---

# Achats : une commande compte une fois, quelle que soit la quantité
def test_purchases_variant_counts_orders(orders):
    scores = fit_popular(orders, by=PURCHASES)
    assert scores.to_dict() == {"FS-000A": 4, "FS-000B": 3, "FS-000C": 1}


# Villageois distincts : un gros acheteur ne fait pas la popularité à lui seul
def test_distinct_villagers_variant(orders):
    scores = fit_popular(orders, by=DISTINCT_VILLAGERS)
    assert scores.index.tolist()[0] == "FS-000B"
    assert scores["FS-000A"] == 1


def test_unknown_variant_is_explicit(orders):
    with pytest.raises(ValueError, match="Variante inconnue"):
        fit_popular(orders, by="bells")


# --- Recommandation ---

def test_global_top_k(orders):
    assert recommend_popular(fit_popular(orders), k=2) == ["FS-000A", "FS-000B"]


# Par catégorie ou par rayon
def test_by_category_and_aisle(orders, catalog):
    scores = fit_popular(orders)
    assert recommend_popular(scores, k=5, category="Bakery", catalog=catalog) == ["FS-000A", "FS-000C"]
    assert recommend_popular(scores, k=5, category="Food", catalog=catalog) == ["FS-000A", "FS-000B", "FS-000C"]


# Le filtre retire l'allergène déclaré et on prend le suivant dans le classement
def test_safety_filter_is_applied(orders, catalog):
    scores = fit_popular(orders)
    assert recommend_popular(scores, k=2, catalog=catalog, declared_allergens=["gluten"]) == ["FS-000B", "FS-000C"]


# Le filtre par paquets va chercher plus loin quand le haut du classement n'est pas sûr
def test_safety_filter_looks_beyond_first_chunk(orders, catalog, monkeypatch):
    monkeypatch.setattr(popular, "CHUNK_SIZE", 1)
    scores = fit_popular(orders)
    assert recommend_popular(scores, k=1, catalog=catalog, declared_allergens=["gluten", "milk"]) == ["FS-000C"]


def test_catalog_is_required_to_filter(orders):
    with pytest.raises(ValueError, match="catalogue"):
        recommend_popular(fit_popular(orders), declared_allergens=["milk"])


# --- Raisons ---

def test_reasons_for_each_variant(orders, catalog):
    purchases = recommend_popular_with_reasons(fit_popular(orders), PURCHASES, k=1)
    assert purchases == [{"product_id": "FS-000A", "score": 4.0, "reason": "Populaire sur l'île"}]

    distinct = recommend_popular_with_reasons(
        fit_popular(orders, DISTINCT_VILLAGERS), DISTINCT_VILLAGERS, k=1, category="Dairy & Eggs", catalog=catalog
    )
    assert distinct[0]["reason"] == "Acheté par 3 villageois au rayon produits laitiers et œufs"


# --- Sur les vraies données ---

# Les listes restent courtes, sans doublon, et sans allergène déclaré
def test_real_data_short_and_safe():
    orders = pd.read_csv(DATA_DIR / "flowshopper_orders.csv")
    catalog = pd.read_csv(DATA_DIR / "flowshopper_catalog.csv", keep_default_na=False)
    for by in (PURCHASES, DISTINCT_VILLAGERS):
        top = recommend_popular(fit_popular(orders, by), k=5, catalog=catalog, declared_allergens=["milk", "gluten"])
        assert len(top) == 5 == len(set(top))
        allergens = catalog.set_index("id").loc[top, "allergens"]
        assert all(a and "milk" not in a and "gluten" not in a for a in allergens)
