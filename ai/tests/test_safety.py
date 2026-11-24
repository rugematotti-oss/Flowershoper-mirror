# Tests du filtre allergènes et régimes (P1)

import pytest


# Un produit avec un allergène déclaré n'est jamais recommandé
@pytest.mark.skip(reason="À compléter quand safety.py sera implémenté")
def test_declared_allergen_is_never_recommended():
    pass


# Un champ allergène inconnu n'est jamais considéré comme sûr
@pytest.mark.skip(reason="À compléter quand safety.py sera implémenté")
def test_unknown_allergen_is_not_safe():
    pass


# Les régimes déclarés sont respectés
@pytest.mark.skip(reason="À compléter quand safety.py sera implémenté")
def test_declared_diet_is_respected():
    pass
