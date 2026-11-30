"""Literature-derived feature profiles of the ten subtypes (canonical_profiles.csv), used by stage S16.

The CSV was written by the literature agent (Plan item F, Phase 5): one row per subtype and feature, with how many
papers support the feature for that subtype and how strongly. Features whose ID starts with DQ are questions of our
500; those starting with B0 were found in the literature and are not in our question set.
"""
from pathlib import Path

import numpy as np
import pandas as pd

# order on the page: benign, indeterminate, malignant (as in S6 and S11)
CLASS_ORDER = ["NEVUS", "DF", "VASC", "FLAT_PIG", "INFLAM", "INDET_EPI", "INDET_MEL", "BCC", "SCC", "MEL"]
GROUP = {"NEVUS": "benign", "DF": "benign", "VASC": "benign", "FLAT_PIG": "benign", "INFLAM": "benign",
         "INDET_EPI": "indeterminate", "INDET_MEL": "indeterminate", "BCC": "malignant", "SCC": "malignant", "MEL": "malignant"}
INT_COLS = ["supporting_papers", "strong_papers_towards", "link_papers_towards", "link_papers_away", "strong_papers_away",
            "freq_papers", "case_reports_present", "cited_claim_rows"]


def load(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path)
    unknown = set(d.class_short) - set(CLASS_ORDER)
    if unknown:
        raise ValueError(f"classes not in CLASS_ORDER: {sorted(unknown)}")
    if d.duplicated(["class_short", "feature_id"]).any():
        raise ValueError("a feature appears twice within one class")
    for c in INT_COLS:
        d[c] = d[c].fillna(0).astype(int)
    d["ours"] = d.feature_id.str.startswith("DQ")
    d["reported_2plus_papers"] = d.reported_2plus_papers.astype(bool)
    return d


def two_plus(d: pd.DataFrame, min_papers: int) -> pd.DataFrame:
    """Rows reported in at least min_papers papers. Checks that the agent's flag agrees with supporting_papers."""
    flag = d.supporting_papers >= 2
    if not (flag == d.reported_2plus_papers).all():
        raise ValueError("reported_2plus_papers disagrees with supporting_papers >= 2")
    return d[d.supporting_papers >= min_papers].copy()


def short_mask(d: pd.DataFrame, min_supporting: int, min_strong: int) -> pd.Series:
    return (d.supporting_papers >= min_supporting) & (d.strong_papers_towards >= min_strong)


def overlap(d: pd.DataFrame, classes: list[str]) -> dict:
    """Pairwise overlap of the feature sets of the classes.

    shared       features listed for both classes
    jaccard      shared / features listed for either (1 = identical lists)
    containment  shared / size of the smaller list (1 = the smaller list lies wholly inside the larger)
    """
    sets = {c: set(d.loc[d.class_short == c, "feature_id"]) for c in classes}
    n = len(classes)
    shared, jac, cont = (np.zeros((n, n)) for _ in range(3))
    for i, a in enumerate(classes):
        for j, b in enumerate(classes):
            s = len(sets[a] & sets[b])
            u = len(sets[a] | sets[b])
            m = min(len(sets[a]), len(sets[b]))
            empty = not sets[a] or not sets[b]   # an empty list overlaps nothing: undefined, not 0
            shared[i, j], jac[i, j], cont[i, j] = s, (np.nan if empty else s / u), (np.nan if empty else s / m)
    count = d.groupby("feature_id").class_short.nunique()
    uniq = {c: int(sum(count[f] == 1 for f in sets[c])) for c in classes}
    nearest = {}
    for i, c in enumerate(classes):
        row = [(jac[i, j], classes[j]) for j in range(n) if j != i and not np.isnan(jac[i, j])]
        nearest[c] = max(row)[1] if row and max(row)[0] > 0 else None
    return {"classes": classes, "size": {c: len(sets[c]) for c in classes}, "shared": shared, "jaccard": jac,
            "containment": cont, "unique": uniq, "nearest": nearest, "n_classes_per_feature": count}


def overlap_table(o: dict, label: str) -> pd.DataFrame:
    cl, rows = o["classes"], []
    for i, a in enumerate(cl):
        for j, b in enumerate(cl):
            if j > i:
                rows.append({"set": label, "class_a": a, "class_b": b, "n_a": o["size"][a], "n_b": o["size"][b],
                             "shared": int(o["shared"][i, j]), "jaccard": o["jaccard"][i, j], "containment": o["containment"][i, j]})
    return pd.DataFrame(rows)
