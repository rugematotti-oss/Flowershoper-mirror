import math

import pandas as pd

from flowshopper_ai.evaluation import (
    catalog_coverage,
    evaluate,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)

RECS = ["A", "B", "C", "D", "E"]
RELEVANT = {"B", "D", "X", "Y"}


def test_precision():
    assert precision_at_k(RECS, RELEVANT, 5) == 2 / 5


def test_recall():
    assert recall_at_k(RECS, RELEVANT, 5) == 2 / 4


def test_perfect_list_has_ndcg_one():
    assert ndcg_at_k(["B", "D"], {"B", "D"}, 2) == 1.0


def test_order_matters_for_ndcg():
    assert ndcg_at_k(["B", "A"], {"B"}, 2) > ndcg_at_k(["A", "B"], {"B"}, 2)


def test_ndcg_value():
    assert math.isclose(ndcg_at_k(["A", "B"], {"B"}, 2), 1 / math.log2(3))


def test_empty_relevant():
    assert recall_at_k(RECS, set(), 5) == 0.0
    assert ndcg_at_k(RECS, set(), 5) == 0.0


def test_short_list_is_penalised():
    assert precision_at_k(["B"], {"B"}, 5) == 1 / 5


def test_coverage():
    recs = {"V-1": ["A", "B"], "V-2": ["B", "C"]}
    assert catalog_coverage(recs, 10) == 3 / 10


def _test_frame():
    return pd.DataFrame({
        "user_id": ["V-1", "V-1", "V-2"],
        "product_id": ["A", "B", "C"],
    })


def test_evaluate_perfect_recommender():
    truth = {"V-1": ["A", "B"], "V-2": ["C"]}
    scores = evaluate(lambda u, k: truth[u], pd.DataFrame(), _test_frame(), k=2)
    assert scores["recall@2"] == 1.0
    assert scores["ndcg@2"] == 1.0
    assert scores["n_users"] == 2.0


def test_evaluate_useless_recommender():
    scores = evaluate(lambda u, k: ["Z"], pd.DataFrame(), _test_frame(), k=2)
    assert scores["precision@2"] == 0.0
    assert scores["recall@2"] == 0.0


def test_evaluate_respects_k():
    # un recommandeur qui renvoie trop de produits est coupé à k
    scores = evaluate(lambda u, k: ["A", "B", "C", "D"], pd.DataFrame(), _test_frame(), k=1)
    assert scores["precision@1"] == 0.5  # V-1 : "A" est bon, V-2 : "A" ne l'est pas