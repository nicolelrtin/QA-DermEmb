"""Helpers for S18 trainpage: the numbers behind the page on the training images that are not already a stage output.
Everything here reads cross-validated (out-of-fold) predictions or fold scores that S10 wrote; nothing is refitted."""
import numpy as np
import pandas as pd


def fold_scores(ridge_dir, task: str, metric: str, subset: str = "all images", set_: str = "all") -> pd.DataFrame:
    """S10's score on each of its outer test folds (repeat, fold, value) for one task, question set and image subset."""
    f = pd.read_csv(ridge_dir / "metrics_folds.csv")
    f = f[(f.task == task) & (f.set == set_) & (f.grouping == "patient") & (f.subset == subset)]
    return f[["repeat", "fold", "n_test", metric]].rename(columns={metric: "value"}).sort_values(["repeat", "fold"]).reset_index(drop=True)


def describe(v) -> dict:
    v = np.asarray(v, float)
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=0)), "min": float(v.min()), "max": float(v.max()),
            "folds": [round(float(x), 4) for x in v]}


def answerer_row(ridge_dir, info: dict) -> dict:
    """One answering model's cross-validated ridge scores on the training images, from its S10 output folder."""
    out = dict(info)
    for key, task, metric in [("bacc", "flat_10c", "balanced_accuracy"), ("f1", "flat_10c", "macro_f1"), ("auroc", "s1_2c", "auroc"),
                              ("spec95", "s1_2c", "spec_at_sens95")]:
        out[key] = describe(fold_scores(ridge_dir, task, metric).value)
        out[key + "_derm"] = describe(fold_scores(ridge_dir, task, metric, "dermoscopic only").value)
    ctrl = fold_scores(ridge_dir, "s1_2c", "auroc", set_="control question")
    out["direct"] = describe(ctrl.value) if len(ctrl) else None
    out["n_test"] = fold_scores(ridge_dir, "flat_10c", "balanced_accuracy").n_test.tolist()
    meta = pd.read_csv(ridge_dir / "final_models" / "final_models.csv")
    out["n_questions"] = int(meta[(meta.task == "flat_10c") & (meta.set == "all")].n_questions.iloc[0])
    return out


def paired(a: dict, b: dict, key: str) -> dict:
    """Fold-by-fold difference a - b of one score (the folds are the same images for every answering model)."""
    d = np.asarray(a[key]["folds"]) - np.asarray(b[key]["folds"])
    return {"mean": float(d.mean()), "sd": float(d.std(ddof=0)), "higher": int((d > 0).sum()), "of": int(len(d))}


def mean_over_repeats(o: pd.DataFrame, cols: list, ids: list) -> np.ndarray:
    """Out-of-fold probabilities averaged over S10's repeats, rows in the order of ids (NaN where an image has none)."""
    return o.groupby("image_id")[cols].mean().reindex(ids).values


def pair_auroc(o10: pd.DataFrame, neg: str, pos: str) -> list:
    """Two subtypes told apart by the ten-subtype model: AUROC of P(pos) / (P(pos) + P(neg)) on the images of the two
    subtypes, once per repeat of the cross-validation."""
    from sklearn.metrics import roc_auc_score
    out = []
    for _, g in o10.groupby("repeat"):
        g = g[g.true.isin([neg, pos])]
        s = g[f"p::{pos}"] / (g[f"p::{pos}"] + g[f"p::{neg}"])
        out.append(float(roc_auc_score((g.true == pos).astype(int), s)))
    return out


def value_hist(v, bins: int = 20) -> list:
    return np.histogram(np.asarray(v, float), bins=bins, range=(0, 1))[0].tolist()
