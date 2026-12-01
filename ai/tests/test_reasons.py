# Tests des phrases d'explication (P1)

import pytest

from flowshopper_ai.reasons import (
    MAX_LENGTH,
    aisle_name,
    bought_before_reason,
    buy_again_reason,
    cold_start_reason,
    for_you_reason,
    nutriscore_phrase,
    popular_reason,
    price_difference,
    replacement_reason,
    similar_reason,
    usual_reason,
)


# --- Habituels ---

def test_usual_reason_counts_last_orders():
    assert usual_reason(8, 10) == "Dans 8 de vos 10 dernières commandes"


def test_usual_reason_all_orders_and_single_order():
    assert usual_reason(5, 5) == "Dans toutes vos 5 dernières commandes"
    assert usual_reason(1, 1) == "Dans votre dernière commande"


# Produit habituel qui n'apparaît plus dans les dernières commandes
def test_bought_before_reason():
    assert bought_before_reason(3) == "Vous l'avez déjà acheté 3 fois"
    assert bought_before_reason(1) == "Vous l'avez déjà acheté"


# --- Populaires ---

def test_popular_reason_variants():
    assert popular_reason() == "Populaire sur l'île"
    assert popular_reason("Bakery") == "Populaire au rayon boulangerie"
    assert popular_reason(n_villagers=312) == "Acheté par 312 villageois"
    assert popular_reason("Pantry", n_villagers=40) == "Acheté par 40 villageois au rayon épicerie"


# Un rayon inconnu garde son nom plutôt que de planter
def test_unknown_aisle_keeps_its_name():
    assert aisle_name("Garden") == "Garden"


# --- N'oubliez pas… ---

def test_buy_again_reason():
    assert buy_again_reason(3, 7) == "Vous en achetez environ toutes les semaines"
    assert buy_again_reason(9, 7) == "Dernier achat il y a 9 jours, d'habitude toutes les semaines"
    assert buy_again_reason(2, 10) == "Vous en achetez environ tous les 10 jours"
    assert buy_again_reason(40, 30) == "Dernier achat il y a 40 jours, d'habitude tous les mois"


@pytest.mark.parametrize("interval, words", [(1, "tous les jours"), (14, "toutes les deux semaines")])
def test_buy_again_frequency_words(interval, words):
    assert buy_again_reason(0, interval).endswith(words)


# --- Similaires et remplacement ---

def test_price_difference():
    assert price_difference(1.0, 2.0) == "moins cher"
    assert price_difference(3.0, 2.0) == "plus cher"
    assert price_difference(2.02, 2.0) is None
    assert price_difference(2.0, 0) is None


def test_nutriscore_phrase():
    assert nutriscore_phrase("a") == "Nutri-Score A"
    assert nutriscore_phrase("") is None
    assert nutriscore_phrase(None) is None


def test_similar_reason_joins_common_and_differences():
    reason = similar_reason(["même type de pain"], ["moins cher", None, "Nutri-Score A"])
    assert reason == "Même type de pain, moins cher, Nutri-Score A"
    assert similar_reason(["similaire à votre produit habituel"], ["moins cher"]) == (
        "Similaire à votre produit habituel, moins cher"
    )


def test_replacement_reason():
    assert replacement_reason("out_of_stock") == "Pour remplacer un produit en rupture"
    assert replacement_reason("allergen") == "Sans les allergènes que vous avez déclarés"
    assert replacement_reason("other") == "Produit proche"


# --- Choisi pour vous et cold start ---

def test_for_you_reason():
    assert for_you_reason("baguette") == "Les villageois qui achètent votre baguette achètent aussi ceci"


def test_cold_start_reason():
    assert cold_start_reason("Dairy & Eggs") == "Parce que vous aimez le rayon produits laitiers et œufs"
    assert cold_start_reason() == "Populaire sur l'île"


# --- Règles communes ---

# Une raison reste courte, même avec un nom de produit très long
def test_reasons_are_short():
    long_name = "Coral Bay Gourmet Extra Large Family Pack of Organic Sourdough Baguettes 12 pieces"
    reason = for_you_reason(long_name)
    assert len(reason) <= MAX_LENGTH
    assert reason.endswith("…")


# Aucune raison vide
def test_empty_parts_give_empty_reason():
    assert similar_reason([], []) == ""
