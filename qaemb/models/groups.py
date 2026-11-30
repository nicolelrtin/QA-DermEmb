"""Cross-validation groups: which images must sit in the same fold.

Folds are grouped by ISIC patient where ISIC records one, else by lesion; images whose pictures are near-identical
(difference hash within max_ham of 256 bits) are merged into one group. Introduced in S10 on 2026-11-15 (FINDINGS 22:
`lesion_id` is unique per image in the beta set, so grouping by lesion grouped nothing); S6 and S8 use the same rule
from 2026-11-20.
"""
import numpy as np
import pandas as pd

from ..config import ROOT


def dhash(path, size=16):
    from PIL import Image

    im = Image.open(path)
    im.draft("L", (64, 64))
    a = np.asarray(im.convert("L").resize((size + 1, size), Image.LANCZOS), float)
    return (a[:, 1:] > a[:, :-1]).flatten()


def build_groups(man, meta, by: str, max_ham: int, n_jobs: int):
    """Group label per image, the near-duplicate pairs found, and their number.

    man: manifest frame with image_id, path and patient_id (S0 stores the lesion there); meta: ISIC metadata indexed
    by isic_id. by = "patient" uses meta.patient_id where present, "lesion" keeps man.patient_id."""
    from joblib import Parallel, delayed

    ids = list(man.image_id)
    H = np.array(Parallel(n_jobs=n_jobs)(delayed(dhash)(p) for p in man.path))
    D = (H[:, None, :] != H[None, :, :]).sum(2)
    iu = np.triu_indices(len(ids), 1)
    close = np.where(D[iu] <= max_ham)[0]
    pairs = pd.DataFrame({"image_a": [ids[iu[0][k]] for k in close], "image_b": [ids[iu[1][k]] for k in close],
                          "hamming": D[iu][close]})
    base = man.patient_id.astype(str).values.copy()                      # S0 stores lesion_id as patient_id
    if by == "patient":
        pid = meta.patient_id.reindex(ids).values
        base = np.where(pd.notna(pid), pid.astype(str), base)
    parent = {g: g for g in base}

    def find(g):
        while parent[g] != g:
            parent[g] = parent[parent[g]]
            g = parent[g]
        return g
    for a, b in zip(iu[0][close], iu[1][close]):
        parent[find(base[a])] = find(base[b])
    return np.array([find(g) for g in base]), pairs, int((D[iu] <= max_ham).sum())


def fold_groups(cfg, man: pd.DataFrame, by: str, max_ham: int, n_jobs: int = 16) -> tuple[np.ndarray, pd.DataFrame | None]:
    """Groups for the outer and inner folds of S6 and S8, and a table of them (None for the old lesion grouping).

    by = "lesion" reproduces the grouping S6 and S8 used before 2026-11-20 (man.patient_id, which S0 fills from
    split.group_column = lesion_id). Synthetic runs have no images, so they always group by lesion."""
    lesion = man.patient_id.astype(str).values
    if by == "lesion" or "path" not in man.columns:
        return lesion, None
    meta = pd.read_csv(ROOT / cfg.explore.metadata, dtype={"patient_id": str, "lesion_id": str}).set_index("isic_id")
    g, _, n_dup = build_groups(man, meta, by, max_ham, n_jobs)
    tab = pd.DataFrame({"image_id": man.image_id.values, "group": g, "lesion_id": lesion})
    print(f"  folds grouped by {by}: {tab.group.nunique()} groups for {len(tab)} images "
          f"({(tab.group.value_counts() > 1).sum()} with several images); {n_dup} near-duplicate pairs merged", flush=True)
    return g, tab
