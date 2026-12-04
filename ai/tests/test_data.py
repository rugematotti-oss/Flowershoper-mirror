import pandas as pd
import pytest

from flowshopper_ai.data import hide_history, temporal_split


@pytest.fixture
def orders():
    # V-1 : 4 commandes, V-2 : 2 commandes, V-3 : 1 seule (doit être exclu)
    rows = []
    for user, n in [("V-1", 4), ("V-2", 2), ("V-3", 1)]:
        for k in range(1, n + 1):
            for product in ("FS-0001", f"FS-00{k + 1:02d}"):
                rows.append({
                    "order_id": f"{user}-O{k}",
                    "user_id": user,
                    "order_number": k,
                    "order_date": pd.Timestamp("2025-11-01") + pd.Timedelta(days=7 * k),
                    "product_id": product,
                    "quantity": 1,
                })
    return pd.DataFrame(rows)


def test_no_order_in_both_sets(orders):
    train, test = temporal_split(orders)
    assert set(train["order_id"]).isdisjoint(set(test["order_id"]))


def test_train_strictly_before_test(orders):
    train, test = temporal_split(orders)
    last_train = train.groupby("user_id")["order_number"].max()
    first_test = test.groupby("user_id")["order_number"].min()
    assert (last_train < first_test.loc[last_train.index]).all()


def test_test_is_last_order(orders):
    _, test = temporal_split(orders)
    assert set(test["order_id"]) == {"V-1-O4", "V-2-O2"}


def test_single_order_users_excluded(orders):
    train, test = temporal_split(orders)
    assert "V-3" not in set(train["user_id"]) | set(test["user_id"])


def test_hide_history_keeps_only_first_orders(orders):
    hidden = hide_history(orders, ["V-1"], keep_orders=2)
    assert hidden.loc[hidden["user_id"] == "V-1", "order_number"].max() == 2
    # les autres villageois ne sont pas touchés
    assert len(hidden[hidden["user_id"] != "V-1"]) == len(orders[orders["user_id"] != "V-1"])


def test_hide_history_zero_orders_removes_villager(orders):
    hidden = hide_history(orders, ["V-1"], keep_orders=0)
    assert "V-1" not in set(hidden["user_id"])