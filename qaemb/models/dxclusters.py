"""Helpers for S17 dxclusters: which clusters of questions distinguish the ten subtypes.

A cluster is a set of questions whose answers rise and fall together across the images (S15: complete linkage on
1 - |rho|, Spearman). Its members carry a direction relative to the cluster's central question (+1 with it, -1 against
it). Everything here is computed with the opposite members reversed, so "the cluster is higher in a subtype" always
means "in the direction of its central question". A question that joins no cluster is kept as a group of one.
"""
import numpy as np
import pandas as pd
from scipy.stats import rankdata

from . import qclusters as qc


# ------------------------------------------------------------------ groups of questions at one |rho| cut
def groups_at(L, R: np.ndarray, r_min: float) -> list[dict]:
    """The clusters (two or more questions) and the single questions left over when the tree L is cut at |rho| = r_min,
    in the left-to-right order of the tree. Each: members (question indices, leaf order), signs, central question."""
    from scipy.cluster.hierarchy import leaves_list

    lab = qc.cut(L, r_min)
    order = [int(i) for i in leaves_list(L)]
    out = []
    for k in sorted(set(lab)):
        mem = np.array([i for i in order if lab[i] == k])
        if len(mem) >= 2:
            sg, central = qc.signs(R, mem)
        else:
            sg, central = np.ones(1), int(mem[0])
        out.append({"k": int(k), "members": mem, "signs": sg, "central": central})
    return out


def group_scores(Z: np.ndarray, groups: list[dict]) -> np.ndarray:
    """Images x groups: the mean of each group's standardised answers, opposite members reversed."""
    return np.column_stack([(Z[:, g["members"]] * g["signs"]).mean(1) for g in groups])


# ------------------------------------------------------------------ one-versus-rest AUROC
def auroc_matrix(S: np.ndarray, y_idx: np.ndarray, K: int) -> np.ndarray:
    """Groups x K: the AUROC of each column of S for one subtype against the other nine (Mann-Whitney on ranks, ties
    averaged). 0.5 = the score does not separate the subtype; above 0.5 = higher in the subtype; below = lower."""
    Rk = rankdata(S, axis=0)
    Y = np.eye(K)[y_idx]
    n1 = Y.sum(0)
    n0 = len(S) - n1
    U = Y.T @ Rk - (n1 * (n1 + 1) / 2)[:, None]
    return (U / (n1 * n0)[:, None]).T


def peak(A: np.ndarray) -> pd.DataFrame:
    """Per row of an AUROC matrix: the subtype furthest from 0.5 (index and AUROC), that distance, the second
    furthest, and the gap between the two distances ("subtype uniqueness": 0 = two subtypes tie)."""
    d = np.abs(A - 0.5)
    o = np.argsort(-d, axis=1, kind="stable")
    rows = np.arange(len(A))
    return pd.DataFrame({"best": o[:, 0], "best_auroc": A[rows, o[:, 0]], "best_dist": d[rows, o[:, 0]],
                         "second": o[:, 1], "second_auroc": A[rows, o[:, 1]], "gap": d[rows, o[:, 0]] - d[rows, o[:, 1]]})


def shuffled_label_auroc(S: np.ndarray, y_idx: np.ndarray, K: int, rng, n_perm: int) -> dict:
    """The same AUROCs with the subtype labels shuffled across images: where "no association" sits. Returns the mean
    AUROC, the mean distance from 0.5, the largest distance in any cell, and the 95th percentile of each group's best
    distance (the value a group's best subtype has to beat)."""
    best, cells = [], []
    for _ in range(n_perm):
        A = auroc_matrix(S, rng.permutation(y_idx), K)
        cells.append(A.ravel())
        best.append(np.abs(A - 0.5).max(1))
    cells, best = np.concatenate(cells), np.concatenate(best)
    return {"n_perm": int(n_perm), "mean_auroc": float(cells.mean()), "mean_dist": float(np.abs(cells - 0.5).mean()),
            "max_dist": float(np.abs(cells - 0.5).max()), "best_dist_95": float(np.quantile(best, 0.95)),
            "best_dist_max": float(best.max())}


def half_split_peak(S: np.ndarray, y_idx: np.ndarray, K: int, rng, n_split: int) -> dict:
    """Disjoint halves of the images (stratified on subtype): per group, the share of splits in which both halves
    name the same best subtype, and the mean absolute difference of the best subtype's AUROC between halves."""
    G = S.shape[1]
    same, diff = np.zeros(G), np.zeros(G)
    strata = [np.where(y_idx == k)[0] for k in range(K)]
    for _ in range(n_split):
        a, b = [], []
        for g in strata:
            p = rng.permutation(g)
            a.append(p[: len(p) // 2]); b.append(p[len(p) // 2:])
        a, b = np.concatenate(a), np.concatenate(b)
        Aa, Ab = auroc_matrix(S[a], y_idx[a], K), auroc_matrix(S[b], y_idx[b], K)
        pa, pb = peak(Aa), peak(Ab)
        same += (pa.best.values == pb.best.values)
        diff += np.abs(pa.best_auroc.values - Ab[np.arange(G), pa.best.values])
    return {"same_peak_share": same / n_split, "peak_auroc_abs_diff": diff / n_split}


# ------------------------------------------------------------------ how often the questions are affirmed
def yes_overlap(B: np.ndarray, mem, sg, floor: int) -> dict:
    """Agreement of a group's members in their plain yes/no answers (B: images x questions, True where P(yes) >= 0.5).

    overlap   For every member affirmed on at least `floor` images, and every other member: of the images where the
              first is affirmed, the share where the second is affirmed too (for a pair that moves in opposite
              directions, the share where the second is not affirmed). The mean over these ordered pairs.
    expected  The same shares if the two questions were unrelated (the second question's overall rate of that
              answer). An overlap close to this value is no agreement, however high it is.
    phi       The correlation of the two yes/no columns, opposite pairs reversed; mean over the pairs in which both
              questions have at least `floor` images on each side (yes and no). 0 = unrelated, 1 = identical.
    """
    mem, sg = np.asarray(mem), np.asarray(sg)
    ny = B[:, mem].sum(0)
    n = len(B)
    sh, ex, pairs = [], [], []
    for a, i in enumerate(mem):
        if ny[a] < floor:
            continue
        on = B[:, i]
        for b, j in enumerate(mem):
            if a == b:
                continue
            same = sg[a] * sg[b] > 0
            p = B[on, j].mean()
            base = B[:, j].mean()
            sh.append(p if same else 1 - p)
            ex.append(base if same else 1 - base)
            pairs.append({"given": int(i), "other": int(j), "opposite": bool(not same), "n_given": int(ny[a]),
                          "share": float(sh[-1]), "expected": float(ex[-1])})
    ph = []
    for a in range(len(mem)):
        for b in range(a + 1, len(mem)):
            if min(ny[a], n - ny[a], ny[b], n - ny[b]) >= floor:
                ph.append(sg[a] * sg[b] * np.corrcoef(B[:, mem[a]], B[:, mem[b]])[0, 1])
    return {"overlap": float(np.mean(sh)) if sh else np.nan, "expected": float(np.mean(ex)) if ex else np.nan,
            "phi": float(np.mean(ph)) if ph else np.nan, "n_pairs_overlap": len(sh), "n_pairs_phi": len(ph), "pairs": pairs}


def affirmed(B: np.ndarray, mem, sg) -> np.ndarray:
    """Per image, whether the group is affirmed: more than half of its members are answered in the group's direction
    ("yes" for members that move with the central question, not "yes" for the opposite ones). For one question this is
    its own "yes"."""
    mem, sg = np.asarray(mem), np.asarray(sg)
    aligned = np.where(sg > 0, B[:, mem], ~B[:, mem])
    return aligned.mean(1) > 0.5


# ------------------------------------------------------------------ ridge weight per group
def ridge_sums(W: np.ndarray, groups: list[dict]) -> np.ndarray:
    """Groups x K: the ridge coefficients of a group's members summed per subtype, opposite members reversed. Ridge
    spreads its weight over correlated questions, so one question's coefficient understates what the group carries;
    the sum does not."""
    return np.vstack([(W[g["members"]] * g["signs"][:, None]).sum(0) for g in groups])


# ------------------------------------------------------------------ rarely affirmed questions
def composition(on: np.ndarray, y_idx: np.ndarray, K: int) -> dict:
    """Subtype make-up of a set of images against the base rates: counts, the share of the set in each subtype, the
    ratio of that share to the subtype's share of all images (1 = as expected), and the share of each subtype's images
    that are in the set."""
    cnt = np.bincount(y_idx[on], minlength=K).astype(float)
    tot = np.bincount(y_idx, minlength=K).astype(float)
    share = cnt / max(cnt.sum(), 1)
    base = tot / tot.sum()
    return {"count": cnt.astype(int), "share": share, "ratio": share / base, "within_subtype": cnt / tot}


def best_partner(on: np.ndarray, partners: np.ndarray, exclude: np.ndarray) -> tuple[int, float, float]:
    """Among the partner sets (images x partners, True where the partner is affirmed), the one that holds the largest
    share of the images in `on` beyond what its size alone would give: returns (index, share of `on` inside it, the
    partner's overall share of the images). Partners flagged in `exclude` are skipped. (-1, nan, nan) if none."""
    inside = partners[on].mean(0)
    base = partners.mean(0)
    excess = np.where(exclude, -np.inf, inside - base)
    if not np.isfinite(excess).any():
        return -1, np.nan, np.nan
    j = int(np.argmax(excess))
    return j, float(inside[j]), float(base[j])


# ------------------------------------------------------------------ the shortened list
def passes(tab: pd.DataFrame, auroc_dist: float, yes: float, overlap: float, ridge: float) -> np.ndarray:
    """Which clusters meet all four lines: the best subtype's AUROC at least `auroc_dist` from 0.5, at least two
    members each affirmed on at least the share `yes` of the images, yes/no overlap at least `overlap`, and summed
    ridge weight at least `ridge`. Clusters without a measurable overlap fail."""
    return ((tab.best_dist.values >= auroc_dist) & (tab.yes_second.values >= yes)
            & (np.nan_to_num(tab.overlap.values, nan=-1.0) >= overlap) & (tab.ridge_total.values >= ridge))
