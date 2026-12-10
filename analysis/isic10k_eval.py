"""Shared zero-leakage loader, 10-subtype Ridge fitter, and patient-bootstrap evaluator for ISIC 10k train -> val."""
import json
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from qaemb.config import ROOT
from qaemb.models import valscore as vs
from qaemb.models.cv import outer_splits
from qaemb.stages.s10_ridge import grid_values
from qaemb.stages.s11_subtypes import collapse_malignant
from qaemb.stages.s6_classify import SHORT

MANIFEST_CSV = ROOT / "data/isic_10class_10000/manifest.csv"
METADATA_CSV = ROOT / "data/isic_10class_10000/isic_metadata.csv"

TRAIN_MAN = ROOT / "outputs/qaemb/manifest/59e05ba38e52/manifest.parquet"
VAL_UNSHARED_MAN = ROOT / "outputs/qaemb/manifest/e5e429eded73/manifest.parquet"
VAL_SHARED_MAN = ROOT / "outputs/qaemb/manifest/340c17e7c3d4/manifest.parquet"

TRAIN_GROUPS_CSV = ROOT / "outputs/qaemb/ridge/19bc6e97b79d/groups.csv"
TRAIN_OOF_PARQUET = ROOT / "outputs/qaemb/ridge/19bc6e97b79d/oof_predictions.parquet"
FROZEN_JOBLIB = ROOT / "outputs/qaemb/ridge/19bc6e97b79d/final_models/flat_10c_all.joblib"
VALSCORE_DIR = ROOT / "outputs/qaemb/valscore/a1b8317b3190"

EMBED_DIRS = {
    "sonnet": {
        "train": ROOT / "outputs/qaemb/embed/c92d1c279545",
        "val_unshared": ROOT / "outputs/qaemb/embed/fc9b83e7d5c8",
        "val_shared": ROOT / "outputs/qaemb/embed/4e8b772afe0a",
    },
    "qwen": {
        "train": ROOT / "outputs/qaemb/embed/b1857ec18fe7",
        "val_unshared": ROOT / "outputs/qaemb/embed/765922e1d9a5",
        "val_shared": ROOT / "outputs/qaemb/embed/224949ccbd62",
    },
    "skingpt": {
        "train": ROOT / "outputs/qaemb/embed/dd945334aa3d",
        "val_unshared": ROOT / "outputs/qaemb/embed/60ba90c53c03",
        "val_shared": ROOT / "outputs/qaemb/embed/dec7bf1dd12d",
    },
}


def load_isic10k_train_val(seed: int = 0, n_boot: int = 1000) -> dict:
    """Load ISIC 10k train (7,000) and val (1,104 unshared + 396 shared = 1,500) with strict leakage guards."""
    raw_man = pd.read_csv(MANIFEST_CSV, dtype={"patient_id": str, "lesion_id": str}).set_index("isic_id")
    test_ids = set(raw_man.index[raw_man.split == "test"])
    meta = pd.read_csv(METADATA_CSV, dtype={"patient_id": str, "lesion_id": str}).set_index("isic_id")

    man_tr = pd.read_parquet(TRAIN_MAN)
    man_vu = pd.read_parquet(VAL_UNSHARED_MAN)
    man_vs = pd.read_parquet(VAL_SHARED_MAN)
    man_vu["part"] = "unshared"
    man_vs["part"] = "shared"
    man_val = pd.concat([man_vu, man_vs], ignore_index=True)

    ids_tr = list(man_tr.image_id.astype(str))
    ids_val = list(man_val.image_id.astype(str))

    assert len(ids_tr) == 7000 and len(set(ids_tr)) == 7000
    assert len(ids_val) == 1500 and len(set(ids_val)) == 1500
    assert not (set(ids_tr) & test_ids), "LEAKAGE: test ID in train!"
    assert not (set(ids_val) & test_ids), "LEAKAGE: test ID in val!"
    assert not (set(ids_tr) & set(ids_val)), "LEAKAGE: image overlap between train and val!"
    assert set(raw_man.loc[ids_tr, "split"]) == {"train"}
    assert set(raw_man.loc[ids_val, "split"]) == {"val"}

    mt = meta.reindex(ids_tr)
    mv = meta.reindex(ids_val)
    les_tr = set(mt.lesion_id.dropna()) | set(man_tr.patient_id.astype(str))
    les_val = set(mv.lesion_id.dropna()) | set(man_val.patient_id.astype(str))
    assert not (les_tr & les_val), f"LEAKAGE: lesion overlap {len(les_tr & les_val)}"

    frozen = joblib.load(FROZEN_JOBLIB)
    classes = list(frozen["classes"])
    qids_120 = list(frozen["all_question_ids"])
    assert len(qids_120) == 120 and "DQC01" not in qids_120

    # Labels
    def _labels(ids):
        sub = raw_man.loc[ids]
        c10 = np.array([SHORT[v] for v in sub.label_10c.values])
        c3 = sub.label_3c.values.astype(str)
        y = np.array([classes.index(v) for v in c10], dtype=int)
        return c10, c3, y

    c10_tr, g3_tr, y_tr = _labels(ids_tr)
    c10_val, g3_val, y_val = _labels(ids_val)

    grp_map = {c: g3_tr[y_tr == i][0] for i, c in enumerate(classes)}
    # Majority melanocytic flag per subtype from training metadata
    mel_tr = mt.melanocytic.astype(str).eq("True").values | mt.melanocytic.eq(True).values
    lineage_map = {c: bool(mel_tr[y_tr == i].mean() >= 0.5) for i, c in enumerate(classes)}

    # Train patient+dhash groups from S10 (verified identical across all models)
    g_tr_df = pd.read_csv(TRAIN_GROUPS_CSV).set_index("image_id")
    groups_tr = g_tr_df.loc[ids_tr, "group"].values.astype(str)

    # Validation patient groups & bootstrap indices (same seed=0, n_boot=1000 as S19)
    groups_val = vs.patient_groups(meta, ids_val)
    part_val = man_val.part.values
    subsets = {"all": np.ones(len(ids_val), dtype=bool), "unshared": part_val == "unshared"}
    rng = np.random.default_rng(seed)
    boots = {s: vs.boot_indices(groups_val[m], n_boot, rng) for s, m in subsets.items()}

    return {
        "raw_man": raw_man,
        "meta": meta,
        "man_tr": man_tr,
        "man_val": man_val,
        "ids_tr": ids_tr,
        "ids_val": ids_val,
        "paths_tr": [str(ROOT / p) for p in man_tr.path],
        "paths_val": [str(ROOT / p) for p in man_val.path],
        "classes": classes,
        "qids_120": qids_120,
        "grp3": grp_map,
        "lineage": lineage_map,
        "y_tr": y_tr,
        "g3_tr": g3_tr,
        "groups_tr": groups_tr,
        "y_val": y_val,
        "g3_val": g3_val,
        "part_val": part_val,
        "groups_val": groups_val,
        "image_type_tr": raw_man.loc[ids_tr, "image_type"].values,
        "image_type_val": raw_man.loc[ids_val, "image_type"].values,
        "subsets": subsets,
        "boots": boots,
    }


def load_wide_matrix(model_key: str, source: str, data: dict) -> tuple[np.ndarray, np.ndarray]:
    """Load [7000, 120] train and [1500, 120] val aligned to frozen 120 question IDs."""
    dirs = EMBED_DIRS[model_key]
    qids = data["qids_120"]
    fname = f"X_image_{source}.parquet"
    X_tr = pd.read_parquet(dirs["train"] / fname).loc[data["ids_tr"], qids].values.astype(np.float64)
    X_vu = pd.read_parquet(dirs["val_unshared"] / fname).loc[data["man_val"].loc[data["part_val"] == "unshared", "image_id"], qids]
    X_vs = pd.read_parquet(dirs["val_shared"] / fname).loc[data["man_val"].loc[data["part_val"] == "shared", "image_id"], qids]
    X_val = pd.concat([X_vu, X_vs]).loc[data["ids_val"], qids].values.astype(np.float64)
    assert not np.isnan(X_tr).any() and not np.isnan(X_val).any()
    return X_tr, X_val


def make_ridge_pipe(solver: str = "lbfgs", max_iter: int = 3000, seed: int = 0) -> Pipeline:
    return Pipeline([
        ("scale", StandardScaler()),
        ("clf", LogisticRegression(l1_ratio=0.0, solver=solver, class_weight="balanced",
                                   max_iter=max_iter, tol=1e-4, random_state=seed)),
    ])


def _fit_one_outer(X, y, groups, tr, te, grid, solver, max_iter, inner_folds, seed):
    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    k = min(inner_folds, int(np.bincount(y[tr]).min()))
    gs = GridSearchCV(
        make_ridge_pipe(solver, max_iter, seed),
        {"clf__C": grid},
        scoring="neg_log_loss",
        cv=StratifiedGroupKFold(k, shuffle=True, random_state=seed),
        n_jobs=1,
        refit=True,
        error_score="raise",
    )
    gs.fit(X[tr], y[tr], groups=groups[tr])
    return gs.best_estimator_.predict_proba(X[te]), float(gs.best_params_["clf__C"])


def score_probs_val(P_val: np.ndarray, cutoff: float, data: dict, subset_name: str = "all") -> tuple[dict, dict]:
    """Compute S19-compatible 10-subtype + collapsed + naevus-melanoma scores with 1,000 patient bootstraps."""
    mask = data["subsets"][subset_name]
    boots = data["boots"][subset_name]
    classes = data["classes"]
    grp3 = data["grp3"]

    P = P_val[mask]
    y = data["y_val"][mask]
    g3 = data["g3_val"][mask]
    bm = np.isin(g3, ["benign", "malignant"])
    y2 = (g3 == "malignant").astype(int)
    pm = collapse_malignant(P, classes, grp3)
    kn = classes.index("benign melanocytic")
    kp = classes.index("malignant melanocytic")
    nmm = np.isin(y, [kn, kp])
    snm = P[:, kp] / np.clip(P[:, kp] + P[:, kn], 1e-12, None)

    def fn(ix):
        s = slice(None) if ix is None else ix
        t = vs.ten_scores(y[s], P[s])
        b = bm[s]
        two = vs.two_scores(y2[s][b], pm[s][b], cutoff)
        return {
            "bacc": t["bacc"],
            "f1": t["f1"],
            "accuracy": t["accuracy"],
            "top2": t["top2"],
            "top3": t["top3"],
            "auroc_collapsed": two["auroc"],
            "sens_at_cutoff": two["sens_at_cutoff"],
            "spec_at_cutoff": two["spec_at_cutoff"],
            "auroc_nm": vs.auroc((y[s] == kp)[nmm[s]], snm[s][nmm[s]]),
        }

    return vs.boot_scores(fn, boots)


def fit_and_eval_10c(
    name: str,
    X_tr: np.ndarray,
    X_val: np.ndarray,
    data: dict,
    solver: str = "lbfgs",
    log10_C: tuple[int, int] = (-7, 0),
    pipe_factory=None,
    param_grid: dict | None = None,
    prior_correct: bool = False,
    n_jobs: int = 16,
    outer_cv_for_cutoff: bool = True,
    ref_raw: dict | None = None,
) -> dict:
    """Fit 10-subtype model on 7k train, freeze 95%-sens collapse_malignant cutoff, score on 1.5k & 1.1k val."""
    assert len(X_tr) == 7000 and len(X_val) == 1500
    assert not np.isnan(X_tr).any() and not np.isnan(X_val).any()

    y_tr = data["y_tr"]
    g_tr = data["groups_tr"]
    g3_tr = data["g3_tr"]
    classes = data["classes"]
    grp3 = data["grp3"]
    grid = grid_values(*log10_C)

    if pipe_factory is None:
        pipe_factory = lambda seed: make_ridge_pipe(solver=solver, max_iter=3000, seed=seed)
    if param_grid is None:
        param_grid = {"clf__C": grid}

    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    warnings.filterwarnings("ignore", category=UserWarning)

    # 1. Fit final model on all 7,000 train via 5-fold grouped inner CV
    gs_final = GridSearchCV(
        pipe_factory(0),
        param_grid,
        scoring="neg_log_loss",
        cv=StratifiedGroupKFold(5, shuffle=True, random_state=0),
        n_jobs=min(n_jobs, 32),
        refit=True,
        error_score="raise",
    )
    gs_final.fit(X_tr, y_tr, groups=g_tr)
    best = gs_final.best_estimator_
    best_params = gs_final.best_params_

    def _predict_proba(est, Z, tr_y=y_tr):
        P = est.predict_proba(Z)
        if prior_correct:
            prior = np.bincount(tr_y, minlength=len(classes)) / len(tr_y)
            P = P / prior
            P = P / P.sum(1, keepdims=True)
        return P

    P_val = _predict_proba(best, X_val)

    # 2. Freeze 95%-sensitivity collapse_malignant cutoff on 7k train CV
    if outer_cv_for_cutoff:
        splits = outer_splits(y_tr, g_tr, folds=5, repeats=5, seed=0)
        def _one_split(r, f, tr, te):
            warnings.filterwarnings("ignore", category=ConvergenceWarning)
            warnings.filterwarnings("ignore", category=UserWarning)
            sd = 1000 * r + f
            gs = GridSearchCV(
                pipe_factory(sd),
                param_grid,
                scoring="neg_log_loss",
                cv=StratifiedGroupKFold(3, shuffle=True, random_state=sd),
                n_jobs=1,
                refit=True,
                error_score="raise",
            )
            gs.fit(X_tr[tr], y_tr[tr], groups=g_tr[tr])
            return r, te, _predict_proba(gs.best_estimator_, X_tr[te], y_tr[tr])

        outs = Parallel(n_jobs=n_jobs)(delayed(_one_split)(r, f, tr, te) for r, f, tr, te in splits)
        oof_P = np.full((5, len(y_tr), len(classes)), np.nan)
        for r, te, P_te in outs:
            oof_P[r, te] = P_te
        bm_tr = np.isin(g3_tr, ["benign", "malignant"])
        y2_tr = (g3_tr[bm_tr] == "malignant").astype(int)
        per_rep = []
        for r in range(5):
            pm_r = collapse_malignant(oof_P[r, bm_tr], classes, grp3)
            per_rep.append(vs.cutoff_for_sensitivity(y2_tr, pm_r, 0.95))
        cutoff = float(np.mean(per_rep))
        train_cv_bacc = float(np.mean([vs.ten_scores(y_tr, oof_P[r])["bacc"] for r in range(5)]))
    else:
        # 5-fold grouped CV with best_params (parallel across folds)
        def _one_cv(f, tr, te):
            warnings.filterwarnings("ignore", category=ConvergenceWarning)
            warnings.filterwarnings("ignore", category=UserWarning)
            est = pipe_factory(f).set_params(**best_params)
            est.fit(X_tr[tr], y_tr[tr])
            return te, _predict_proba(est, X_tr[te], y_tr[tr])

        cv_splits = list(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(X_tr, y_tr, g_tr))
        cv_outs = Parallel(n_jobs=min(n_jobs, 5))(delayed(_one_cv)(f, tr, te) for f, (tr, te) in enumerate(cv_splits))
        oof_P = np.zeros((len(y_tr), len(classes)))
        for te, p_te in cv_outs:
            oof_P[te] = p_te
        bm_tr = np.isin(g3_tr, ["benign", "malignant"])
        y2_tr = (g3_tr[bm_tr] == "malignant").astype(int)
        cutoff = vs.cutoff_for_sensitivity(y2_tr, collapse_malignant(oof_P[bm_tr], classes, grp3), 0.95)
        train_cv_bacc = float(vs.ten_scores(y_tr, oof_P)["bacc"])

    # Check boundary warning for C if applicable
    edge_warn = ""
    if "clf__C" in best_params:
        c_val = float(best_params["clf__C"])
        if np.isclose(c_val, min(grid)) or np.isclose(c_val, max(grid)):
            edge_warn = f"C={c_val} on grid boundary [{min(grid)}, {max(grid)}]"

    res, raw, diffs = {}, {}, {}
    for sub in ("all", "unshared"):
        res[sub], raw[sub] = score_probs_val(P_val, cutoff, data, sub)
        if ref_raw and sub in ref_raw:
            diffs[sub] = {
                k: vs.paired_difference(raw[sub][k], ref_raw[sub][k], res[sub][k]["value"], float(np.mean(ref_raw[sub][k])))
                for k in ("bacc", "auroc_collapsed", "auroc_nm")
            }

    return {
        "name": name,
        "best_params": best_params,
        "edge_warn": edge_warn,
        "cutoff": cutoff,
        "train_cv_bacc": train_cv_bacc,
        "P_val": P_val,
        "res": res,
        "raw": raw,
        "diffs": diffs,
    }


def flatten_summary_rows(result: dict, ref_res: dict | None = None) -> list[dict]:
    rows = []
    for sub, n_img in (("all", 1500), ("unshared", 1104)):
        r = result["res"][sub]
        d = result.get("diffs", {}).get(sub, {})
        row = {
            "model": result["name"],
            "subset": sub,
            "n_images": n_img,
            "best_params": json.dumps(result["best_params"]),
            "edge_warn": result["edge_warn"],
            "train_cv_bacc": round(result["train_cv_bacc"], 4),
            "cutoff_95sens": round(result["cutoff"], 4),
        }
        for k in ("bacc", "f1", "top3", "auroc_collapsed", "sens_at_cutoff", "spec_at_cutoff", "auroc_nm"):
            row[k] = round(r[k]["value"], 4)
            row[f"{k}_lo"] = round(r[k]["lo"], 4)
            row[f"{k}_hi"] = round(r[k]["hi"], 4)
        if d:
            for k in ("bacc", "auroc_collapsed", "auroc_nm"):
                if ref_res and sub in ref_res:
                    pt = r[k]["value"] - ref_res[sub][k]["value"]
                else:
                    pt = d[k]["value"]
                row[f"diff_{k}"] = round(pt, 4)
                row[f"diff_{k}_lo"] = round(d[k]["lo"], 4)
                row[f"diff_{k}_hi"] = round(d[k]["hi"], 4)
                row[f"p_beat_{k}"] = round(d[k]["share_higher"], 3)
        rows.append(row)
    return rows
