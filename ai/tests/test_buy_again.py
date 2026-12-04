import pandas as pd
import numpy as np
import pytest
from flowshopper_ai.recommenders.buy_again import recommend_buy_again
from flowshopper_ai.recommenders.buy_again import (
    load_buy_again_model, save_buy_again_model, train_buy_again,
)

from flowshopper_ai.recommenders.buy_again import FEATURE_COLUMNS, build_features


def _orders(n_orders=5):
    rows = []
    for k in range(1, n_orders + 1):
        for p in ("A", "B") if k % 2 else ("A",):
            rows.append({"order_id": f"O{k}", "user_id": "V-1", "order_number": k,
                         "order_date": pd.Timestamp("2025-11-01") + pd.Timedelta(days=7 * k),
                         "product_id": p, "quantity": 1})
    return pd.DataFrame(rows)


def test_features_do_not_use_future_orders():
    base = _orders(5)
    # on change complètement la dernière commande (la 5e)
    changed = base[base["order_number"] != 5].copy()
    changed = pd.concat([changed, pd.DataFrame([{
        "order_id": "O5", "user_id": "V-1", "order_number": 5,
        "order_date": pd.Timestamp("2026-01-01"), "product_id": "Z", "quantity": 1}])])

    a = build_features(base)
    b = build_features(changed)

    # les lignes dont la commande cible est < 5 doivent être identiques
    # (la cible t=4 -> 5e commande; on compare donc les cibles t=1..3)
    a_early = a[a["n_history_orders"] <= 3].sort_values(["n_history_orders", "product_id"])
    b_early = b[b["n_history_orders"] <= 3].sort_values(["n_history_orders", "product_id"])
    pd.testing.assert_frame_equal(
        a_early[FEATURE_COLUMNS + ["label"]].reset_index(drop=True),
        b_early[FEATURE_COLUMNS + ["label"]].reset_index(drop=True),
    )


def test_first_order_has_no_training_row():
    feats = build_features(_orders(3))
    assert feats["n_history_orders"].min() >= 1


def test_inference_features_have_no_label():
    feats = build_features(_orders(4), with_labels=False)
    assert "label" not in feats.columns
    assert set(feats["product_id"]) == {"A", "B"}

class FakeModel:
    """Faux modèle : le score vaut n_purchases / 10, donc on connaît le résultat à l'avance."""
    def predict_proba(self, X):
        p = X["n_purchases"].to_numpy() / 10
        return np.column_stack([1 - p, p])


def _candidates():
    rows = []
    for product, n in [("A", 9), ("B", 8), ("C", 5), ("D", 2)]:
        row = {c: 0 for c in FEATURE_COLUMNS}
        row.update(user_id="V-1", product_id=product, n_purchases=n)
        rows.append(row)
    return pd.DataFrame(rows)


def test_recommend_keeps_only_products_above_threshold():
    assert recommend_buy_again(FakeModel(), _candidates(), "V-1", k=5, threshold=0.7) == ["A", "B"]


def test_recommend_respects_k():
    assert recommend_buy_again(FakeModel(), _candidates(), "V-1", k=1, threshold=0.0) == ["A"]


def test_recommend_stays_silent_when_not_confident():
    assert recommend_buy_again(FakeModel(), _candidates(), "V-1", k=5, threshold=0.95) == []


def test_recommend_unknown_villager_returns_empty_list():
    assert recommend_buy_again(FakeModel(), _candidates(), "V-9999") == []

def test_save_and_load_roundtrip(tmp_path):
    feats = build_features(_orders(6))
    model = train_buy_again(feats, "logistic_regression")
    path = tmp_path / "buy_again.joblib"
    save_buy_again_model(model, path, "logistic_regression", 0.7)

    bundle = load_buy_again_model(path)
    assert bundle["threshold"] == 0.7
    assert bundle["feature_columns"] == FEATURE_COLUMNS
    X = feats[FEATURE_COLUMNS]
    assert (bundle["model"].predict_proba(X) == model.predict_proba(X)).all()


def test_missing_model_gives_explicit_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="train_all"):
        load_buy_again_model(tmp_path / "absent.joblib")

def test_ranking_is_deterministic_when_scores_tie():
    rows = _candidates()
    rows["n_purchases"] = 5   # tous les candidats ont alors le même score avec FakeModel
    a = recommend_buy_again(FakeModel(), rows, "V-1", k=4, threshold=0.0)
    b = recommend_buy_again(FakeModel(), rows.sample(frac=1, random_state=0), "V-1", k=4, threshold=0.0)
    assert a == b == ["A", "B", "C", "D"]