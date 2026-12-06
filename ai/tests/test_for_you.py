
import pandas as pd
import pytest

from flowshopper_ai.recommenders.for_you import (
    fit_collaborative,
    recommend_for_you,
)


@pytest.fixture
def orders():
    return pd.DataFrame(
        [
            ("u1", "p1", 2),
            ("u1", "p2", 1),
            ("u2", "p1", 1),
            ("u2", "p2", 2),
            ("u2", "p3", 1),
            ("u3", "p3", 2),
            ("u3", "p4", 1),
            ("u4", "p3", 1),
            ("u4", "p4", 2),
        ],
        columns=["user_id", "product_id", "quantity"],
    )


class FakeContentModel:
    idx = {"p1": 0, "p2": 1, "p3": 2, "p4": 3}

    def recommend(self, product_id, k=5, mode="blend"):
        recommendations = {
            "p1": [
                {"product_id": "p3", "score": 0.9},
                {"product_id": "p4", "score": 0.5},
            ],
            "p2": [
                {"product_id": "p3", "score": 0.7},
            ],
        }
        return recommendations.get(product_id, [])[:k]


@pytest.mark.parametrize("method", ["item_knn", "svd"])
def test_recommends_unpurchased_products(orders, method):
    model = fit_collaborative(orders, method=method)

    results = recommend_for_you(
        model, None, "u1", k=5, alpha=0.5
    )

    assert results
    assert "p1" not in results
    assert "p2" not in results
    assert set(results).issubset({"p3", "p4"})


def test_combines_collaborative_and_content(orders):
    model = fit_collaborative(orders, method="item_knn")

    results = recommend_for_you(
        model, FakeContentModel(), "u1", k=2, alpha=0.5
    )

    assert results
    assert all(product in {"p3", "p4"} for product in results)


def test_unknown_villager_returns_empty_list(orders):
    model = fit_collaborative(orders)

    assert recommend_for_you(model, None, "unknown") == []


def test_quantity_is_aggregated(orders):
    model = fit_collaborative(orders)

    user_index = model.user_index["u1"]
    product_index = model.product_index["p1"]

    assert model.matrix[user_index, product_index] == 2


def test_invalid_method_raises_error(orders):
    with pytest.raises(ValueError, match="method"):
        fit_collaborative(orders, method="invalid")


def test_invalid_alpha_raises_error(orders):
    model = fit_collaborative(orders)

    with pytest.raises(ValueError, match="alpha"):
        recommend_for_you(model, None, "u1", alpha=1.5)


def test_invalid_k_raises_error(orders):
    model = fit_collaborative(orders)

    with pytest.raises(ValueError, match="k"):
        recommend_for_you(model, None, "u1", k=0)


def test_missing_columns_raise_error():
    orders = pd.DataFrame({"user_id": ["u1"]})

    with pytest.raises(ValueError, match="Missing required"):
        fit_collaborative(orders)


def test_non_positive_quantity_raises_error():
    orders = pd.DataFrame(
        [("u1", "p1", 0)],
        columns=["user_id", "product_id", "quantity"],
    )

    with pytest.raises(ValueError, match="positive finite"):
        fit_collaborative(orders)
def test_alpha_zero_does_not_fall_back_to_collaborative(orders):
    model = fit_collaborative(orders, method="item_knn")

    results = recommend_for_you(
        model, None, "u1", k=5, alpha=0.0
    )

    assert results == []


def test_alpha_one_does_not_calculate_content_channel(orders):
    class FailingContentModel:
        idx = FakeContentModel.idx

        def recommend(self, *args, **kwargs):
            raise AssertionError(
                "Content channel must not run when alpha=1"
            )

    model = fit_collaborative(orders, method="item_knn")

    results = recommend_for_you(
        model,
        FailingContentModel(),
        "u1",
        k=5,
        alpha=1.0,
    )

    assert results


def test_detailed_recommendations_return_scores(orders):
    from flowshopper_ai.recommenders.for_you import (
        recommend_for_you_detailed,
    )

    model = fit_collaborative(orders, method="item_knn")

    results = recommend_for_you_detailed(
        model, FakeContentModel(), "u1", k=5, alpha=0.5
    )

    assert results
    assert all("product_id" in item for item in results)
    assert all("score" in item for item in results)
    assert all(0 <= item["score"] <= 1 for item in results)


def test_detailed_recommendations_are_ranked(orders):
    from flowshopper_ai.recommenders.for_you import (
        recommend_for_you_detailed,
    )

    model = fit_collaborative(orders, method="item_knn")

    results = recommend_for_you_detailed(
        model, FakeContentModel(), "u1", k=5, alpha=0.5
    )

    scores = [item["score"] for item in results]

    assert scores == sorted(scores, reverse=True)


def test_original_interface_still_returns_product_ids(orders):
    model = fit_collaborative(orders, method="item_knn")

    results = recommend_for_you(model, None, "u1")

    assert all(isinstance(item, str) for item in results)