# Tests du filtre allergènes et régimes (P1)

import pandas as pd
import pytest

from flowshopper_ai.config import DATA_DIR
from flowshopper_ai.safety import (
    DECLARED_ALLERGEN,
    DIET_NOT_MET,
    NON_EDIBLE_CATEGORIES,
    UNKNOWN_ALLERGENS,
    exclusion_reason,
    filter_safe,
    is_safe,
    safe_mask,
)


# Petit catalogue de test : allergènes et labels déjà en listes, comme data.load_catalog
@pytest.fixture
def catalog():
    return pd.DataFrame(
        [
            {"id": "FS-0001", "category": "Food", "allergens": ["gluten"], "labels": ["vegan"]},
            {"id": "FS-0002", "category": "Food", "allergens": ["eggs", "gluten", "milk"], "labels": ["vegetarian"]},
            {"id": "FS-0003", "category": "Food", "allergens": [], "labels": ["vegan", "gluten_free"]},
            {"id": "FS-0004", "category": "Food", "allergens": ["soy"], "labels": ["vegan", "gluten_free"]},
            {"id": "FS-0005", "category": "Food", "allergens": ["fish"], "labels": []},
            {"id": "FS-0006", "category": "Household", "allergens": [], "labels": ["ecolabel"]},
            {"id": "FS-0007", "category": "Baby", "allergens": [], "labels": []},
            {"id": "FS-0008", "category": "Beverages", "allergens": [], "labels": ["vegan"]},
            {"id": "FS-0009", "category": "Personal Care", "allergens": [], "labels": []},
            {"id": "FS-0010", "category": "Pet", "allergens": [], "labels": []},
            {"id": "FS-0011", "category": "Pet", "allergens": ["fish"], "labels": []},
        ]
    )


def product(catalog, product_id):
    return catalog.set_index("id", drop=False).loc[product_id]


# --- Allergènes ---

# Un produit avec un allergène déclaré n'est jamais recommandé
def test_declared_allergen_is_never_recommended(catalog):
    ids = catalog["id"].tolist()
    kept = filter_safe(ids, catalog, ["milk"], [])
    assert "FS-0002" not in kept
    assert exclusion_reason(product(catalog, "FS-0002"), ["milk"], []) == DECLARED_ALLERGEN


# Produit comestible (Food, Beverages, Baby) : champ vide = inconnu, jamais sûr pour un allergique
@pytest.mark.parametrize("product_id", ["FS-0003", "FS-0007", "FS-0008"])
def test_unknown_allergen_is_not_safe_for_edible(catalog, product_id):
    assert exclusion_reason(product(catalog, product_id), ["peanuts"], []) == UNKNOWN_ALLERGENS


# Household, Personal Care, Pet : champ vide = ne s'applique pas, donc autorisé
@pytest.mark.parametrize("product_id", ["FS-0006", "FS-0009", "FS-0010"])
def test_empty_allergens_allowed_for_non_edible(catalog, product_id):
    assert is_safe(product(catalog, product_id), ["peanuts", "milk"], [])


# Un allergène déclaré exclut aussi un produit non comestible
def test_declared_allergen_excluded_for_non_edible(catalog):
    assert exclusion_reason(product(catalog, "FS-0011"), ["fish"], []) == DECLARED_ALLERGEN


# Sans allergie déclarée, un champ vide ne pose pas de problème
def test_empty_allergens_ok_without_declared_allergy(catalog):
    assert is_safe(product(catalog, "FS-0003"), [], [])


# Un produit sans l'allergène déclaré et avec un champ renseigné reste proposé
def test_other_allergens_are_kept(catalog):
    assert filter_safe(["FS-0001", "FS-0004"], catalog, ["milk"], []) == ["FS-0001", "FS-0004"]


# Les chaînes brutes du CSV (« a|b ») et la casse sont aussi gérées
def test_raw_csv_strings_and_case():
    raw = pd.Series({"id": "FS-0010", "category": "Food", "allergens": "Eggs|gluten", "labels": "vegetarian"})
    assert not is_safe(raw, "EGGS", "")
    assert is_safe(raw, ["nuts"], ["vegetarian"])


# --- Régimes ---

# Les régimes déclarés sont respectés
def test_declared_diet_is_respected(catalog):
    ids = ["FS-0001", "FS-0002", "FS-0003", "FS-0004", "FS-0005", "FS-0006"]
    assert filter_safe(ids, catalog, [], ["vegan"]) == ["FS-0001", "FS-0003", "FS-0004", "FS-0006"]
    assert exclusion_reason(product(catalog, "FS-0002"), [], ["vegan"]) == DIET_NOT_MET


# Un produit vegan convient aussi à un régime végétarien
def test_vegan_counts_as_vegetarian(catalog):
    assert is_safe(product(catalog, "FS-0001"), [], ["vegetarian"])
    assert not is_safe(product(catalog, "FS-0005"), [], ["vegetarian"])


# Sans gluten : il faut le label, et jamais l'allergène gluten
def test_gluten_free_diet(catalog):
    assert filter_safe(["FS-0001", "FS-0003", "FS-0004"], catalog, [], ["gluten_free"]) == ["FS-0003", "FS-0004"]
    mislabeled = pd.Series({"id": "FS-0011", "category": "Food", "allergens": ["gluten"], "labels": ["gluten_free"]})
    assert not is_safe(mislabeled, [], ["gluten_free"])


# Plusieurs régimes : tous doivent être respectés
def test_several_diets(catalog):
    ids = ["FS-0001", "FS-0002", "FS-0003", "FS-0004", "FS-0005", "FS-0006"]
    assert filter_safe(ids, catalog, [], ["vegan", "gluten_free"]) == ["FS-0003", "FS-0004", "FS-0006"]


# Les régimes ne concernent pas les produits non alimentaires
def test_diets_ignore_non_food(catalog):
    assert is_safe(product(catalog, "FS-0006"), [], ["vegan"])


# --- Liste de recommandations ---

# L'ordre est conservé et un produit inconnu du catalogue est retiré
def test_filter_keeps_order_and_drops_unknown_products(catalog):
    assert filter_safe(["FS-0004", "FS-9999", "FS-0001"], catalog, [], []) == ["FS-0004", "FS-0001"]


# Le masque donne le même résultat que le filtre
def test_safe_mask_matches_filter(catalog):
    mask = safe_mask(catalog, ["gluten"], ["vegan"])
    assert catalog.loc[mask, "id"].tolist() == filter_safe(catalog["id"].tolist(), catalog, ["gluten"], ["vegan"])


# --- Sur les vraies données ---

# Pour chaque villageois allergique du jeu fourni : aucun allergène déclaré, aucun comestible à champ vide
def test_real_catalog_never_lets_a_declared_allergen_through():
    catalog = pd.read_csv(DATA_DIR / "flowshopper_catalog.csv", keep_default_na=False)
    users = pd.read_csv(DATA_DIR / "flowshopper_users.csv", keep_default_na=False)
    allergic = users[users["declared_allergens"] != ""]
    assert len(allergic) == 137
    products = catalog.set_index("id")
    non_edible = set(catalog.loc[catalog["category"].isin(NON_EDIBLE_CATEGORIES), "id"])
    for _, user in allergic.iterrows():
        # Chaîne brute « a|b » comme dans le CSV : plusieurs allergies doivent toutes compter
        kept = set(catalog.loc[safe_mask(catalog, user["declared_allergens"], user["declared_diets"]), "id"])
        declared = set(user["declared_allergens"].split("|"))
        for product_id in kept:
            product_allergens = products.at[product_id, "allergens"]
            assert not declared & set(product_allergens.split("|"))
            assert product_allergens != "" or product_id in non_edible
        # Les produits non comestibles sans allergène renseigné restent proposés
        assert non_edible <= kept
