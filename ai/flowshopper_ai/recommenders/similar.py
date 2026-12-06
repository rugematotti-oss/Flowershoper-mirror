"""Content-based similar products. Modes: tfidf | numeric | blend."""
import re
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

NUTRI = ["energy_kcal", "fat_g", "saturated_fat_g", "sugars_g", "salt_g", "protein_g", "fiber_g"]
NS_MAP = {"A": 1.0, "B": 0.75, "C": 0.5, "D": 0.25, "E": 0.0}
SIZE_RE = re.compile(r"\s*(pack of \d+|\d+(\.\d+)?\s?(kg|g|ml|l|cl)|\d+\s?pieces?)\s*$", re.I)
NON_FOOD = {"Household", "Personal Care", "Pet"}  # allergen field not applicable


def _split(v):
    return set() if pd.isna(v) or v == "" else set(str(v).split("|"))


class SimilarRecommender:
    def __init__(self, w_text=0.55, w_num=0.3, w_sub=0.15, safe_unknown_subcats=("Fruits & Vegetables",)):
        self.w_text, self.w_num, self.w_sub = w_text, w_num, w_sub
        self.safe_unknown_subcats = set(safe_unknown_subcats)

    def fit(self, catalog: pd.DataFrame):
        c = catalog.reset_index(drop=True).copy()
        c = c.rename(columns={"id": "product_id"}) if "id" in c else c
        c["base"] = [SIZE_RE.sub("", n).strip().lower() for n in c["name"]]
        c["base_nb"] = [b.replace(br.lower(), "").strip() if isinstance(br, str) else b for b, br in zip(c["base"], c["brand"])]
        # text WITHOUT brand: brand dominated the ranking
        brand_free = [n.replace(b, "").strip() if isinstance(b, str) else n
                      for n, b in zip(c["name"], c["brand"])]
        c["_text"] = [f"{n} {n} {s} {d}" for n, s, d in
                      zip(brand_free, c["subcategory"].fillna(""), c["description"].fillna(""))]
        self.tfidf = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2), min_df=1)
        self.T = self.tfidf.fit_transform(c["_text"])
        # numeric features, NaN kept as NaN (never imputed to 0)
        f = pd.DataFrame(index=c.index)
        f["price"] = np.log1p(c["unit_price_bells"])
        f["price"] = f.groupby(c["unit_price_basis"])["price"].transform(lambda s: (s - s.mean()) / (s.std() or 1))
        for col in NUTRI:
            values = pd.to_numeric(c[col], errors="coerce")
            x = np.log1p(values)
            f[col] = (x - x.mean()) / (x.std() or 1)
        f["ns"] = c["nutriscore"].map(NS_MAP) * 3  # scaled to ~z range
        self.F = f.to_numpy(float)
        self.w = np.array([1.5] + [0.5] * len(NUTRI) + [1.0])
        self.c = c
        self.idx = {p: i for i, p in enumerate(c["product_id"])}
        return self

    # ---------- scoring ----------
    def _num_sim(self, i):
        d = self.F - self.F[i]
        valid = ~np.isnan(d)
        # price only comparable on the same unit basis
        same = (self.c["unit_price_basis"].to_numpy() == self.c["unit_price_basis"].iat[i])
        valid[:, 0] &= same
        w = np.where(valid, self.w, 0.0)
        dist = np.sqrt(np.nansum(w * np.nan_to_num(d) ** 2, axis=1) / np.maximum(w.sum(1), 1e-9))
        sim = np.exp(-dist)
        sim[w.sum(1) < 1.5] = 0.0   # too few comparable features: no claim
        return sim

    def _text_sim(self, i):
        return (self.T @ self.T[i].T).toarray().ravel()

    # ---------- safety ----------
    def _safe_mask(self, allergens, diets):
        c = self.c
        m = np.ones(len(c), bool)
        allergens, diets = set(allergens or []), set(diets or [])
        if allergens:
            FREE = {"gluten_free": "gluten", "lactose_free": "milk"}
            for j in range(len(c)):
                a = c["allergens"].iat[j]
                if not pd.isna(a):
                    m[j] = not (_split(a) & allergens)
                    continue
                # allergen field empty: layered rule (see DECISIONS.md)
                non_edible = pd.isna(c["energy_kcal"].iat[j])
                produce = c["subcategory"].iat[j] in self.safe_unknown_subcats
                if non_edible or produce:
                    m[j] = True
                else:  # edible + unknown: safe only for allergens its free-from label covers
                    covered = {FREE[l] for l in _split(c["labels"].iat[j]) if l in FREE}
                    m[j] = allergens <= covered
        if diets:
            for j in range(len(c)):
                lab = _split(c["labels"].iat[j])
                m[j] &= diets <= lab           # unknown labels = diet not satisfied
        return m

    # ---------- API ----------
    def recommend(self, product_id, k=5, mode="blend", allergens=None, diets=None,
                  in_stock_only=True, same_subcategory_only=False, min_score=0.2):
        i = self.idx[product_id]
        c = self.c
        t, n = self._text_sim(i), self._num_sim(i)
        if mode == "tfidf": s = t
        elif mode == "numeric": s = n
        else:
            sub = (c["subcategory"] == c["subcategory"].iat[i]).to_numpy().astype(float)
            s = self.w_text * (t / (t.max() or 1)) + self.w_num * n + self.w_sub * sub
        ok = self._safe_mask(allergens, diets)
        ok &= (c["category"] == c["category"].iat[i]).to_numpy()   # same top-level category
        ok &= (c["base"] != c["base"].iat[i]).to_numpy()           # drop same product other size
        ok[i] = False
        if in_stock_only: ok &= (c["stock"] > 0).to_numpy()
        if same_subcategory_only: ok &= (c["subcategory"] == c["subcategory"].iat[i]).to_numpy()
        s = np.where(ok, s, -1)
        top, seen = [], {c["base_nb"].iat[i]}
        for j in np.argsort(-s):
            if s[j] < max(min_score, 1e-9) or len(top) == k: break
            if c["base_nb"].iat[j] in seen: continue   # one entry per product (no size twins)
            seen.add(c["base_nb"].iat[j]); top.append(j)
        return [{"product_id": c["product_id"].iat[j], "name": c["name"].iat[j],
                 "score": round(float(s[j]), 4), "reason": self.reason(i, j)} for j in top]

    def reason(self, i, j):
        c = self.c
        parts = []
        parts.append("same kind of " + c["subcategory"].iat[j].lower()
                     if c["subcategory"].iat[i] == c["subcategory"].iat[j] else "related product")
        if c["unit_price_basis"].iat[i] == c["unit_price_basis"].iat[j]:
            pi, pj = c["unit_price_bells"].iat[i], c["unit_price_bells"].iat[j]
            if pj < pi * 0.9: parts.append("cheaper")
            elif pj > pi * 1.1: parts.append("a bit pricier")
        ni, nj = c["nutriscore"].iat[i], c["nutriscore"].iat[j]
        if isinstance(nj, str):
            parts.append(f"Nutri-Score {nj}" + (" (better)" if isinstance(ni, str) and nj < ni else ""))
        return ", ".join(parts)
