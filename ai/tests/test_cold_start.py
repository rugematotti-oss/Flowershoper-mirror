# Tests du cold start (P2)

import pandas as pd

from flowshopper_ai.recommenders.cold_start import (
    choose_strategy,
    recommend_cold_start,
)


def _catalog():
    rows = [
        # id, category, subcategory, allergens, labels
        ("P1", "Food", "Bakery", ["gluten"], ["vegan"]),
        ("P2", "Food", "Dairy & Eggs", ["milk"], ["vegetarian"]),
        ("P3", "Food", "Pantry", [], ["vegan"]),
        ("P4", "Food", "Pantry", [], []),
        ("P5", "Household", "Cleaning", [], []),
        ("P6", "Food", "Bakery", [], ["vegan"]),
    ]
    return pd.DataFrame(rows, columns=["id", "category", "subcategory", "allergens", "labels"])


POPULARITY = pd.Series({"P1": 100, "P2": 90, "P3": 80, "P4": 70, "P5": 60, "P6": 10})


# Un villageois sans historique reçoit quand même des suggestions
def test_new_villager_gets_recommendations():
    recs = recommend_cold_start({}, _catalog(), POPULARITY, k=3)
    assert recs == ["P1", "P2", "P3"]  # sans préférence : la popularité pure


# Seules les préférences déclarées sont utilisées
def test_only_declared_preferences_are_used():
    inferred = {"bought_gluten_free": True, "probably_celiac": True, "age": 80}
    assert recommend_cold_start(inferred, _catalog(), POPULARITY, k=3) == \
        recommend_cold_start({}, _catalog(), POPULARITY, k=3)


def test_declared_allergen_is_never_recommended():
    recs = recommend_cold_start({"declared_allergens": ["gluten", "milk"]}, _catalog(), POPULARITY, k=6)
    assert "P1" not in recs and "P2" not in recs


def test_declared_diet_is_respected():
    recs = recommend_cold_start({"declared_diets": ["vegan"]}, _catalog(), POPULARITY, k=6)
    assert set(recs) <= {"P1", "P3", "P5", "P6"}  # P5 est non alimentaire : pas concerné


def test_vegan_product_satisfies_vegetarian_diet():
    recs = recommend_cold_start({"declared_diets": ["vegetarian"]}, _catalog(), POPULARITY, k=6)
    assert "P1" in recs and "P2" in recs  # P1 est vegan, P2 végétarien


def test_favorite_categories_come_first():
    recs = recommend_cold_start({"favorite_categories": ["Pantry"]}, _catalog(), POPULARITY, k=3)
    assert recs[:2] == ["P3", "P4"]


def test_allergen_beats_favorite_category():
    prefs = {"favorite_categories": ["Bakery"], "declared_allergens": ["gluten"]}
    assert "P1" not in recommend_cold_start(prefs, _catalog(), POPULARITY, k=6)


# Règle commune de l'équipe (décision du 04/12) pour un champ allergènes vide
def test_empty_allergen_field_follows_team_rule():
    recs = recommend_cold_start({"declared_allergens": ["peanuts"]}, _catalog(), POPULARITY, k=6)
    assert "P5" in recs                          # Household, champ vide : ne s'applique pas, autorisé
    assert not {"P3", "P4", "P6"} & set(recs)    # Food, champ vide : inconnu, exclu


def test_villager_without_allergy_still_gets_products_with_empty_field():
    recs = recommend_cold_start({}, _catalog(), POPULARITY, k=6)
    assert {"P3", "P4", "P5", "P6"} <= set(recs)  # la règle ne s'applique qu'avec une allergie déclarée


def test_strategy_switches_with_history():
    assert choose_strategy(0) == "declared_preferences"
    assert choose_strategy(1) == "preferences_and_history"
    assert choose_strategy(2) == "history"
    assert choose_strategy(10) == "history"
