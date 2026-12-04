"""Helpers for S19 valscore: scoring frozen models once on held-out images, with uncertainty from a bootstrap over
patients. Nothing here fits or tunes anything. Metrics are written with numpy so that a thousand resamples are cheap."""
import numpy as np
import pandas as pd
from scipy.stats import rankdata


# ------------------------------------------------------------------ what is fixed on the training images
def cutoff_for_sensitivity(y: np.ndarray, p: np.ndarray, sens: float) -> float:
    """The highest cutoff t at which the share of positives with p >= t is at least `sens`."""
    pos = np.sort(np.asarray(p, float)[np.asarray(y) == 1])
    k = int(np.floor((1 - sens) * len(pos) + 1e-9))
    return float(pos[k])


def train_cutoff(oof: pd.DataFrame, sens: float) -> dict:
    """P(malignant) cutoff for a target sensitivity, from S10's out-of-fold predictions of the benign-against-malignant
    model on the training images: one cutoff per repeat of the cross-validation, and their mean (the frozen value)."""
    o = oof[(oof.task == "s1_2c") & (oof.set == "all") & (oof.grouping == "patient")]
    per = [cutoff_for_sensitivity((g.true == "malignant").values.astype(int), g["p::malignant"].values, sens) for _, g in o.groupby("repeat")]
    return {"cutoff": float(np.mean(per)), "per_repeat": [float(v) for v in per], "sensitivity_target": float(sens)}


def train_cv_top3(oof: pd.DataFrame, classes: list) -> float:
    """Share of training images whose true subtype is among the three most probable, out of fold, mean over repeats."""
    o = oof[(oof.task == "flat_10c") & (oof.set == "all") & (oof.grouping == "patient")]
    out = []
    for _, g in o.groupby("repeat"):
        P = g[[f"p::{c}" for c in classes]].values
        yi = np.array([classes.index(v) for v in g.true])
        out.append(float((np.argsort(-P, 1)[:, :3] == yi[:, None]).any(1).mean()))
    return float(np.mean(out))


# ------------------------------------------------------------------ metrics
def auroc(y: np.ndarray, s: np.ndarray) -> float:
    """Area under the ROC curve by ranks (ties averaged); nan if one class is absent."""
    y = np.asarray(y).astype(bool)
    n1, n0 = int(y.sum()), int((~y).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    r = rankdata(s)
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def confusion(y: np.ndarray, pred: np.ndarray, K: int) -> np.ndarray:
    return np.bincount(y * K + pred, minlength=K * K).reshape(K, K)


def from_confusion(cm: np.ndarray) -> dict:
    """Balanced accuracy (mean sensitivity over the classes present), macro-F1, accuracy, per-class sensitivity and
    precision, from a confusion matrix (rows true, columns assigned)."""
    tp = np.diag(cm).astype(float)
    n_true, n_pred = cm.sum(1).astype(float), cm.sum(0).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        sens = np.where(n_true > 0, tp / n_true, np.nan)
        prec = np.where(n_pred > 0, tp / n_pred, 0.0)
        f1 = np.where(n_true + n_pred > 0, 2 * tp / (n_true + n_pred), 0.0)
    present = n_true > 0
    return {"bacc": float(np.nanmean(sens[present])), "f1": float(f1[present].mean()), "accuracy": float(tp.sum() / cm.sum()),
            "sens": sens, "prec": prec, "f1_per": f1}


def ten_scores(y: np.ndarray, P: np.ndarray) -> dict:
    """Ten-subtype scores of a probability matrix: balanced accuracy, macro-F1, accuracy, top-2 and top-3."""
    K = P.shape[1]
    order = np.argsort(-P, 1)
    m = from_confusion(confusion(y, order[:, 0], K))
    m["top2"] = float((order[:, :2] == y[:, None]).any(1).mean())
    m["top3"] = float((order[:, :3] == y[:, None]).any(1).mean())
    return m


def two_scores(y2: np.ndarray, p: np.ndarray, cutoff: float) -> dict:
    """Benign against malignant: AUROC, and sensitivity and specificity at a cutoff fixed beforehand."""
    y2 = np.asarray(y2).astype(bool)
    call = np.asarray(p) >= cutoff
    return {"auroc": auroc(y2, p), "sens_at_cutoff": float(call[y2].mean()) if y2.any() else float("nan"),
            "spec_at_cutoff": float((~call[~y2]).mean()) if (~y2).any() else float("nan")}


# ------------------------------------------------------------------ bootstrap over patients
def patient_groups(meta: pd.DataFrame, ids: list) -> np.ndarray:
    """One label per image: the ISIC patient where one is recorded, else the lesion, else the image itself."""
    m = meta.reindex(ids)
    pid = m.patient_id.astype(object).where(m.patient_id.notna() & (m.patient_id.astype(str).str.strip() != ""), None)
    lid = m.lesion_id.astype(object).where(m.lesion_id.notna() & (m.lesion_id.astype(str).str.strip() != ""), None)
    return np.array([f"p:{p}" if p is not None else f"l:{l}" if l is not None else f"i:{i}" for p, l, i in zip(pid, lid, ids)], dtype=object)


def boot_indices(groups: np.ndarray, n_boot: int, rng) -> list:
    """Resamples of the images drawn patient by patient with replacement: each is an array of row positions."""
    codes, inv = np.unique(groups, return_inverse=True)
    rows = [np.where(inv == g)[0] for g in range(len(codes))]
    return [np.concatenate([rows[g] for g in rng.integers(0, len(codes), len(codes))]) for _ in range(n_boot)]


def interval(values, point: float) -> dict:
    """Point estimate with the 2.5th and 97.5th percentiles of the bootstrap values and their standard deviation."""
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if not len(v):
        return {"value": float(point), "lo": None, "hi": None, "se": None}
    return {"value": float(point), "lo": float(np.quantile(v, 0.025)), "hi": float(np.quantile(v, 0.975)), "se": float(v.std())}


def boot_scores(fn, idxs: list) -> dict:
    """fn(None) is the point estimate (a dict of numbers) and fn(idx) the same on one resample; returns
    {name: interval} and the raw bootstrap values {name: array} for paired differences."""
    point = fn(None)
    raw = {k: np.empty(len(idxs)) for k in point}
    for b, ix in enumerate(idxs):
        r = fn(ix)
        for k in point:
            raw[k][b] = r[k]
    return {k: interval(raw[k], point[k]) for k in point}, raw


def paired_difference(raw_a: np.ndarray, raw_b: np.ndarray, point_a: float, point_b: float) -> dict:
    """a - b over the same resamples: the difference, its interval, and the share of resamples in which a is higher."""
    d = np.asarray(raw_a) - np.asarray(raw_b)
    out = interval(d, point_a - point_b)
    out["share_higher"] = float((d > 0).mean())
    return out


# ------------------------------------------------------------------ clustering agreement
def cluster_labels(F: np.ndarray, r_min: float, absolute: bool) -> np.ndarray:
    """S15's clustering of the questions (Spearman, complete linkage on 1 - |rho|, cut at r_min) on the images in F."""
    from . import qclusters as qc
    R = qc.corr(qc.zscore(qc.ranks(F)))
    return qc.cut(qc.complete_tree(R, absolute), r_min)


def pairs_kept(lab_ref: np.ndarray, lab_new: np.ndarray) -> dict:
    """Of the pairs of questions that share a cluster under lab_ref, the share that also share one under lab_new."""
    iu = np.triu_indices(len(lab_ref), 1)
    a, b = lab_ref[iu[0]] == lab_ref[iu[1]], lab_new[iu[0]] == lab_new[iu[1]]
    return {"pairs_together_reference": int(a.sum()), "of_which_together_new": int((a & b).sum()), "pairs_together_new": int(b.sum())}
