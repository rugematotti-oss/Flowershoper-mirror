import os, warnings
import pandas as pd, pytest
from flowshopper_ai.recommenders.similar import SimilarRecommender

CSV = os.environ.get("CATALOG_CSV", "data/raw/flowshopper_catalog.csv")

@pytest.fixture(scope="module")
def rec():
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)   # no nan warnings allowed
        return SimilarRecommender().fit(pd.read_csv(CSV))

def ids(rs): return [r["product_id"] for r in rs]

@pytest.mark.parametrize("mode", ["tfidf", "numeric", "blend"])
def test_modes_run_and_exclude_self(rec, mode):
    out = rec.recommend("FS-0001", 5, mode)
    assert "FS-0001" not in ids(out) and len(out) <= 5

def test_same_category_only(rec):
    c = rec.c.set_index("product_id")
    for pid in ["FS-0001", "FS-0100", "FS-0700"]:
        assert all(c.category[x] == c.category[pid] for x in ids(rec.recommend(pid, 5, "numeric")))

def test_no_size_twin_and_no_dupes(rec):
    out = rec.recommend("FS-0004", 5)
    names = [r["name"] for r in out]
    assert not any("Blueberry muffins" in n and "Driftwood" in n for n in names)
    bases = rec.c.set_index("product_id").base_nb
    assert len({bases[x] for x in ids(out)}) == len(out)

def test_declared_allergen_never_returned(rec):
    c = rec.c.set_index("product_id")
    for al in ["gluten", "milk", "eggs", "nuts", "peanuts", "soy", "fish"]:
        for pid in rec.c.product_id.iloc[::40]:
            for r in rec.recommend(pid, 5, allergens=[al]):
                assert al not in str(c.allergens[r["product_id"]]).split("|")

def test_unknown_allergen_edible_is_not_safe(rec):
    c = rec.c.set_index("product_id")
    for r in rec.recommend("FS-0001", 10, allergens=["milk"]):
        row = c.loc[r["product_id"]]
        if pd.isna(row.allergens):
            assert pd.isna(row.energy_kcal) or row.subcategory == "Fruits & Vegetables"

def test_pipe_separator_multi_allergen(rec):
    c = rec.c.set_index("product_id")
    for r in rec.recommend("FS-0002", 10, allergens=["eggs", "milk"]):
        assert not ({"eggs", "milk"} & set(str(c.allergens[r["product_id"]]).split("|")))

def test_diet_filter(rec):
    c = rec.c.set_index("product_id")
    for r in rec.recommend("FS-0004", 10, diets=["vegan"]):
        assert "vegan" in str(c.labels[r["product_id"]]).split("|")

def test_out_of_stock_excluded(rec):
    c = rec.c.set_index("product_id")
    for pid in rec.c.product_id.iloc[::50]:
        assert all(c.stock[x] > 0 for x in ids(rec.recommend(pid, 5)))

def test_every_result_has_reason(rec):
    assert all(r["reason"] for r in rec.recommend("FS-0001", 5))