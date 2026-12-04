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
    name the same subtype as the one with the highest AUROC, and the mean absolute difference of that subtype's AUROC
    between the halves."""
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
        pa, pb = Aa.argmax(1), Ab.argmax(1)                # the subtype in which each group is most present
        same += (pa == pb)
        diff += np.abs(Aa[np.arange(G), pa] - Ab[np.arange(G), pa])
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


# ------------------------------------------------------------------ every statistic of a set of groups on a set of images
def describe_groups(groups: list[dict], F: np.ndarray, Z: np.ndarray, R: np.ndarray, y: np.ndarray, K: int, W: np.ndarray,
                    topics: np.ndarray, ids: list, floor: int, n_examples: int, r_min: float = np.nan) -> tuple[list[dict], np.ndarray]:
    """All per-group statistics for groups of questions that are given (members, signs, central question), on the
    images in F. The groups may have been defined on other images: S17 defines them on the training images and
    describes them there; S19 describes the same groups on the validation images.

    F  images x questions, P(yes).   Z  the same standardised (with the means and SDs of the images that defined the
    groups).   R  Spearman correlation of the questions on these images.   W  questions x K ridge coefficients.
    floor  the number of "yes" images a member needs before its overlap with the others is measured.

    The subtype a group is named after is the one in which it is most present: the highest one-versus-rest AUROC
    (pres). The subtype in which it is most absent (lowest AUROC) is kept beside it, and so is the subtype furthest
    from 0.5 in either direction (best), which was the label until 2026-12-03. excess = overlap - expected: how much
    more often the members agree in plain yes and no than unrelated questions with the same yes rates would."""
    N = len(F)
    B = F >= 0.5
    nyes = B.sum(0)
    S = group_scores(Z, groups)
    A = auroc_matrix(S, y, K)
    pk = peak(A)
    RS = ridge_sums(W, groups)
    rows, no = [], 0
    for i, g in enumerate(groups):
        mem, sg = np.asarray(g["members"]), np.asarray(g["signs"])
        multi = len(mem) >= 2
        no += multi
        yr = nyes[mem] / N
        ys = np.sort(yr)[::-1]
        on = affirmed(B, mem, sg)
        yo = yes_overlap(B, mem, sg, floor) if multi else {"overlap": np.nan, "expected": np.nan, "phi": np.nan, "n_pairs_overlap": 0, "n_pairs_phi": 0, "pairs": []}
        pv = qc.pair_values(R, mem, sg) if multi else np.array([np.nan])
        pi, pj = np.triu_indices(len(mem), 1)
        tc = pd.Series(topics[mem]).value_counts()
        top = np.argsort(-S[:, i], kind="stable")[: int(n_examples)]
        hi = np.argsort(-A[i], kind="stable")
        lo = int(np.argmin(A[i]))
        rows.append({
            "r_min": r_min, "no": g.get("no", int(no) if multi else None), "n": int(len(mem)), "members": [int(v) for v in mem],
            "signs": [int(v) for v in sg], "central": int(g["central"]), "n_reversed": int((sg < 0).sum()),
            "mean_abs_rho": float(np.mean(pv)), "min_abs_rho": float(np.min(pv)), "sign_conflicts": int((pv < 0).sum()) if multi else 0,
            "n_topics": int(len(tc)), "same_prompt_pair_share": float((topics[mem][pi] == topics[mem][pj]).mean()) if multi else np.nan,
            "yes": [float(v) for v in yr], "yes_top": float(ys[0]), "yes_second": float(ys[1]) if multi else float(ys[0]),
            "set_aside": bool(nyes[mem].max() < floor),
            "overlap": yo["overlap"], "expected": yo["expected"], "excess": yo["overlap"] - yo["expected"], "phi": yo["phi"],
            "n_pairs_overlap": yo["n_pairs_overlap"], "n_pairs_phi": yo["n_pairs_phi"], "pairs": yo["pairs"],
            "affirmed": float(on.mean()), "aff_sub": [float(on[y == k].mean()) if (y == k).any() else np.nan for k in range(K)],
            "auroc": [float(v) for v in A[i]],
            "pres": int(hi[0]), "pres_auroc": float(A[i][hi[0]]), "pres_dist": float(A[i][hi[0]] - 0.5),
            "pres2": int(hi[1]), "pres2_auroc": float(A[i][hi[1]]), "pres_gap": float(A[i][hi[0]] - A[i][hi[1]]),
            "absent": lo, "absent_auroc": float(A[i][lo]),
            "best": int(pk.best[i]), "best_auroc": float(pk.best_auroc[i]),
            "best_dist": float(pk.best_dist[i]), "second": int(pk.second[i]), "second_auroc": float(pk.second_auroc[i]), "gap": float(pk.gap[i]),
            "ridge": [float(v) for v in RS[i]], "ridge_total": float(np.abs(RS[i]).sum()),
            "ridge_pres": float(RS[i][hi[0]]), "ridge_best": float(RS[i][pk.best[i]]), "examples": [ids[j] for j in top]})
    return rows, S


# ------------------------------------------------------------------ the shortened list
def passes(tab: pd.DataFrame, auroc_dist: float, yes: float, excess: float, ridge: float) -> np.ndarray:
    """Which clusters meet all four lines: the AUROC for the subtype the cluster is named after (the one in which it is
    most present) at least `auroc_dist` above 0.5, at least two members each affirmed on at least the share `yes` of
    the images, yes/no overlap at least `excess` above what unrelated questions with the same yes rates would give,
    and summed ridge weight at least `ridge`. Clusters without a measurable overlap fail."""
    return ((tab.pres_dist.values >= auroc_dist) & (tab.yes_second.values >= yes)
            & (np.nan_to_num(tab.excess.values, nan=-9.0) >= excess) & (tab.ridge_total.values >= ridge))
