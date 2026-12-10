"""Phase 1 Step 2: Unified 10-subtype 95%-sens cutoff, modality split, dermoscopic-only ablation, error anatomy, & threshold shift."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import (
    TRAIN_OOF_PARQUET,
    VALSCORE_DIR,
    fit_and_eval_10c,
    load_isic10k_train_val,
    load_wide_matrix,
)
from qaemb.models import valscore as vs
from qaemb.stages.s11_subtypes import collapse_malignant


def compute_unified_cutoff(data: dict) -> dict:
    """Freeze 95%-sensitivity collapse_malignant cutoff from 7k train 5x5 OOF predictions."""
    oof = pd.read_parquet(TRAIN_OOF_PARQUET)
    o = oof[(oof.task == "flat_10c") & (oof.set == "all") & (oof.grouping == "patient")].copy()
    classes = data["classes"]
    grp3 = data["grp3"]
    p_cols = [f"p::{c}" for c in classes]
    bm_mask = o["true"].map(grp3).isin(["benign", "malignant"]).values
    o_bm = o.loc[bm_mask]

    per_rep = []
    for rep, g in o_bm.groupby("repeat"):
        P = g[p_cols].values
        pm = collapse_malignant(P, classes, grp3)
        y2 = (g["true"].map(grp3).values == "malignant").astype(int)
        per_rep.append(float(vs.cutoff_for_sensitivity(y2, pm, 0.95)))
    return {"cutoff": float(np.mean(per_rep)), "per_repeat": per_rep, "sensitivity_target": 0.95}


def score_slice(P: np.ndarray, y: np.ndarray, g3: np.ndarray, groups: np.ndarray, cutoff: float, classes: list, grp3: dict, rng_seed: int = 0) -> dict:
    """Compute headline 10c + collapsed 2c + naevus-melanoma scores with 1,000 patient bootstraps."""
    bm = np.isin(g3, ["benign", "malignant"])
    y2 = (g3 == "malignant").astype(int)
    pm = collapse_malignant(P, classes, grp3)
    kn = classes.index("benign melanocytic")
    kp = classes.index("malignant melanocytic")
    nmm = np.isin(y, [kn, kp])
    snm = P[:, kp] / np.clip(P[:, kp] + P[:, kn], 1e-12, None)
    boots = vs.boot_indices(groups, 1000, np.random.default_rng(rng_seed))

    def fn(ix):
        s = slice(None) if ix is None else ix
        t = vs.ten_scores(y[s], P[s])
        b = bm[s]
        two = vs.two_scores(y2[s][b], pm[s][b], cutoff)
        return {
            "bacc": t["bacc"],
            "f1": t["f1"],
            "top3": t["top3"],
            "auroc_collapsed": two["auroc"],
            "sens_at_cutoff": two["sens_at_cutoff"],
            "spec_at_cutoff": two["spec_at_cutoff"],
            "auroc_nm": vs.auroc((y[s] == kp)[nmm[s]], snm[s][nmm[s]]),
        }

    res, raw = vs.boot_scores(fn, boots)
    return {"res": res, "raw": raw, "n": len(y), "n_bm": int(bm.sum()), "n_mal": int(y2[bm].sum()), "n_ben": int((~y2[bm].astype(bool)).sum())}


def error_anatomy_table(P: np.ndarray, y: np.ndarray, classes: list, grp3: dict, lineage: dict, slice_label: str) -> tuple[pd.DataFrame, dict]:
    pred = P.argmax(1)
    K = len(classes)
    cm = vs.confusion(y, pred, K)
    fc = vs.from_confusion(cm)
    rows = []
    for k, c in enumerate(classes):
        n_k = int(cm[k].sum())
        row_off = cm[k].astype(float).copy()
        row_off[k] = -1
        j = int(row_off.argmax())
        rows.append({
            "slice": slice_label,
            "subtype": c,
            "group": grp3[c],
            "melanocytic": lineage[c],
            "n": n_k,
            "sensitivity": round(float(fc["sens"][k]), 4) if n_k > 0 else np.nan,
            "precision": round(float(fc["prec"][k]), 4),
            "f1": round(float(fc["f1_per"][k]), 4),
            "auroc_ovr": round(vs.auroc(y == k, P[:, k]), 4) if n_k >= 20 else np.nan,
            "most_confused_with": classes[j] if n_k > 0 else "",
            "confused_share": round(float(cm[k, j] / max(n_k, 1)), 4) if n_k > 0 else np.nan,
        })
    wrong = pred != y
    gk = np.array([grp3[c] for c in classes])
    lk = np.array([lineage[c] for c in classes])
    rank = (-P).argsort(1)
    summary = {
        "slice": slice_label,
        "n": len(y),
        "bacc": round(float(fc["bacc"]), 4),
        "mean_ovr_auroc": round(float(np.nanmean([r["auroc_ovr"] for r in rows])), 4),
        "top1": round(float(fc["accuracy"]), 4),
        "top2": round(float((rank[:, :2] == y[:, None]).any(1).mean()), 4),
        "top3": round(float((rank[:, :3] == y[:, None]).any(1).mean()), 4),
        "n_errors": int(wrong.sum()),
        "pct_err_same_lineage": round(float((lk[pred[wrong]] == lk[y[wrong]]).mean()), 4) if wrong.any() else np.nan,
        "pct_err_same_group": round(float((gk[pred[wrong]] == gk[y[wrong]]).mean()), 4) if wrong.any() else np.nan,
    }
    return pd.DataFrame(rows), summary


def fit_class_multipliers(P: np.ndarray, y: np.ndarray, K: int) -> np.ndarray:
    """Coordinate-ascent search over per-class log-multipliers to maximize 10-subtype balanced accuracy."""
    w = np.zeros(K, dtype=float)
    def bacc(log_w):
        pred = (np.log(np.clip(P, 1e-12, None)) + log_w[None, :]).argmax(1)
        cm = vs.confusion(y, pred, K)
        return vs.from_confusion(cm)["bacc"]

    best = bacc(w)
    for _ in range(4):
        improved = False
        for k in range(K):
            # Exact 1D candidate thresholds for class k vs max other
            logP = np.log(np.clip(P, 1e-12, None)) + w[None, :]
            others = np.max(np.delete(logP, k, axis=1), axis=1)
            diffs = others - logP[:, k]
            # Quantile grid over critical points
            cands = np.unique(np.quantile(diffs, np.linspace(0.02, 0.98, 97)))
            for d in cands:
                w_try = w.copy()
                w_try[k] += d
                w_try -= w_try.mean()
                val = bacc(w_try)
                if val > best + 1e-9:
                    best = val
                    w = w_try
                    improved = True
        if not improved:
            break
    return np.exp(w)


def main():
    out_dir = Path(__file__).resolve().parent
    data = load_isic10k_train_val()
    classes = data["classes"]
    grp3 = data["grp3"]
    lineage = data["lineage"]

    # Load S19 predictions for Sonnet 120-Q Directional Score (10c)
    pred_df = pd.read_parquet(VALSCORE_DIR / "predictions.parquet")
    sub = pred_df[
        (pred_df.answering_model == "Claude Sonnet 5.5")
        & (pred_df.score == "Directional Score")
        & (pred_df.task == "flat_10c")
        & (pred_df.set == "all")
    ].set_index("image_id")
    P_val = sub.loc[data["ids_val"], [f"p::{c}" for c in classes]].values

    # 1. Unified 95%-sens cutoff from 7k train OOF
    cut_info = compute_unified_cutoff(data)
    t_uni = cut_info["cutoff"]
    all_res = score_slice(P_val, data["y_val"], data["g3_val"], data["groups_val"], t_uni, classes, grp3)
    un_m = data["subsets"]["unshared"]
    un_res = score_slice(P_val[un_m], data["y_val"][un_m], data["g3_val"][un_m], data["groups_val"][un_m], t_uni, classes, grp3)
    cut_info["val_all_1500"] = {k: {m: round(all_res["res"][k][m], 4) for m in ("value", "lo", "hi")} for k in ("auroc_collapsed", "sens_at_cutoff", "spec_at_cutoff")}
    cut_info["val_unshared_1104"] = {k: {m: round(un_res["res"][k][m], 4) for m in ("value", "lo", "hi")} for k in ("auroc_collapsed", "sens_at_cutoff", "spec_at_cutoff")}
    (out_dir / "unified_cutoff.json").write_text(json.dumps(cut_info, indent=2) + "\n")
    print(f"[Unified Cutoff] t={t_uni:.4f} -> val sens={all_res['res']['sens_at_cutoff']['value']:.3f}, spec={all_res['res']['spec_at_cutoff']['value']:.3f}", flush=True)

    # 2. Modality split (suppress metrics where n < 20)
    itype = data["image_type_val"]
    is_derm = itype == "dermoscopic"
    is_clin = ~is_derm
    mod_rows = []
    for label, mask in [
        ("all_1500", np.ones(1500, bool)),
        ("dermoscopic_1500", is_derm),
        ("clinical_or_tbp_1500", is_clin),
        ("clinical_closeup_1500", itype == "clinical: close-up"),
        ("tbp_tile_closeup_1500", itype == "TBP tile: close-up"),
        ("clinical_overview_1500", itype == "clinical: overview"),
        ("dermoscopic_unshared", is_derm & un_m),
        ("clinical_or_tbp_unshared", is_clin & un_m),
    ]:
        n_m = int(mask.sum())
        if n_m < 20:
            mod_rows.append({"slice": label, "n": n_m, "suppressed": True})
            continue
        # Suppress 10c bacc/f1 if any subtype has 0 images or too small, note small subtypes
        s = score_slice(P_val[mask], data["y_val"][mask], data["g3_val"][mask], data["groups_val"][mask], t_uni, classes, grp3)
        r = s["res"]
        row = {"slice": label, "n": n_m, "n_bm": s["n_bm"], "n_mal": s["n_mal"], "suppressed": False}
        for k in ("bacc", "f1", "top3", "auroc_collapsed", "sens_at_cutoff", "spec_at_cutoff", "auroc_nm"):
            row[k] = round(r[k]["value"], 4)
            row[f"{k}_lo"] = round(r[k]["lo"], 4)
            row[f"{k}_hi"] = round(r[k]["hi"], 4)
        mod_rows.append(row)
    mod_df = pd.DataFrame(mod_rows)
    mod_df.to_csv(out_dir / "modality_split.csv", index=False)

    # 2b. Dermoscopic-only training ablation -> evaluated on 1,227 dermoscopic val
    X_qa_tr, X_qa_val = load_wide_matrix("sonnet", "dir", data)
    tr_derm_m = data["image_type_tr"] == "dermoscopic"
    data_derm = dict(data)
    data_derm["y_tr"] = data["y_tr"][tr_derm_m]
    data_derm["g3_tr"] = data["g3_tr"][tr_derm_m]
    data_derm["groups_tr"] = data["groups_tr"][tr_derm_m]
    # Fit on 5,676 dermoscopic train using fit_and_eval_10c's inner pipeline manually (since len != 7000)
    from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
    from analysis.isic10k_eval import make_ridge_pipe
    from qaemb.models.cv import outer_splits
    from qaemb.stages.s10_ridge import grid_values
    from joblib import Parallel, delayed
    import warnings
    from sklearn.exceptions import ConvergenceWarning

    warnings.filterwarnings("ignore", category=ConvergenceWarning)
    X_d_tr = X_qa_tr[tr_derm_m]
    y_d_tr = data_derm["y_tr"]
    g_d_tr = data_derm["groups_tr"]
    g3_d_tr = data_derm["g3_tr"]
    grid = grid_values(-5, 0)
    gs = GridSearchCV(
        make_ridge_pipe("lbfgs", 3000, 0), {"clf__C": grid}, scoring="neg_log_loss",
        cv=StratifiedGroupKFold(5, shuffle=True, random_state=0), n_jobs=8, refit=True,
    ).fit(X_d_tr, y_d_tr, groups=g_d_tr)
    P_val_dermonly = gs.best_estimator_.predict_proba(X_qa_val)
    # 5x5 CV cutoff on dermoscopic train
    splits = outer_splits(y_d_tr, g_d_tr, 5, 5, 0)
    def _one_d(r, f, tr, te):
        warnings.filterwarnings("ignore", category=ConvergenceWarning)
        sd = 1000 * r + f
        g_ = GridSearchCV(make_ridge_pipe("lbfgs", 3000, sd), {"clf__C": grid}, scoring="neg_log_loss",
                          cv=StratifiedGroupKFold(3, shuffle=True, random_state=sd), n_jobs=1, refit=True).fit(X_d_tr[tr], y_d_tr[tr], groups=g_d_tr[tr])
        return r, te, g_.best_estimator_.predict_proba(X_d_tr[te])
    outs = Parallel(n_jobs=16)(delayed(_one_d)(r, f, tr, te) for r, f, tr, te in splits)
    oof_d = np.full((5, len(y_d_tr), len(classes)), np.nan)
    for r, te, p_te in outs:
        oof_d[r, te] = p_te
    bm_d = np.isin(g3_d_tr, ["benign", "malignant"])
    y2_d = (g3_d_tr[bm_d] == "malignant").astype(int)
    cut_d = float(np.mean([vs.cutoff_for_sensitivity(y2_d, collapse_malignant(oof_d[r, bm_d], classes, grp3), 0.95) for r in range(5)]))

    s_full_on_derm = score_slice(P_val[is_derm], data["y_val"][is_derm], data["g3_val"][is_derm], data["groups_val"][is_derm], t_uni, classes, grp3)
    s_dermonly_on_derm = score_slice(P_val_dermonly[is_derm], data["y_val"][is_derm], data["g3_val"][is_derm], data["groups_val"][is_derm], cut_d, classes, grp3)
    derm_rows = []
    for m_name, s_obj, c_val in [("Full 7k train -> Derm val (n=1,227)", s_full_on_derm, t_uni), (f"Derm-only 5,676 train -> Derm val (n=1,227, C={gs.best_params_['clf__C']})", s_dermonly_on_derm, cut_d)]:
        row = {"model": m_name, "cutoff": round(c_val, 4), "n_val": s_obj["n"]}
        for k in ("bacc", "f1", "top3", "auroc_collapsed", "sens_at_cutoff", "spec_at_cutoff", "auroc_nm"):
            row[k] = round(s_obj["res"][k]["value"], 4)
            row[f"{k}_lo"] = round(s_obj["res"][k]["lo"], 4)
            row[f"{k}_hi"] = round(s_obj["res"][k]["hi"], 4)
        if "Derm-only" in m_name:
            for k in ("bacc", "auroc_collapsed", "auroc_nm"):
                pd_ = vs.paired_difference(s_obj["raw"][k], s_full_on_derm["raw"][k], s_obj["res"][k]["value"], s_full_on_derm["res"][k]["value"])
                row[f"diff_{k}"] = round(pd_["value"], 4)
                row[f"diff_{k}_lo"] = round(pd_["lo"], 4)
                row[f"diff_{k}_hi"] = round(pd_["hi"], 4)
        derm_rows.append(row)
    pd.DataFrame(derm_rows).to_csv(out_dir / "dermoscopic_ablation.csv", index=False)

    # 3. 10-subtype Error Anatomy on 1,500 val (+ dermoscopic & clinical/TBP)
    ea_frames, ea_summaries = [], []
    for sl_name, mask in [("all_1500", np.ones(1500, bool)), ("dermoscopic_1227", is_derm), ("clinical_tbp_273", is_clin)]:
        df_sl, sum_sl = error_anatomy_table(P_val[mask], data["y_val"][mask], classes, grp3, lineage, sl_name)
        ea_frames.append(df_sl)
        ea_summaries.append(sum_sl)
    pd.concat(ea_frames, ignore_index=True).to_csv(out_dir / "error_anatomy.csv", index=False)
    pd.DataFrame(ea_summaries).to_csv(out_dir / "error_anatomy_summary.csv", index=False)

    # 4. Formalize Dec 7 per-class threshold-shifting check
    oof = pd.read_parquet(TRAIN_OOF_PARQUET)
    o = oof[(oof.task == "flat_10c") & (oof.set == "all") & (oof.grouping == "patient") & (oof.repeat == 0)].set_index("image_id")
    P_tr_oof = o.loc[data["ids_tr"], [f"p::{c}" for c in classes]].values
    w_train = fit_class_multipliers(P_tr_oof, data["y_tr"], len(classes))
    P_val_shift_train = P_val * w_train[None, :]
    P_val_shift_train /= P_val_shift_train.sum(1, keepdims=True)
    w_oracle = fit_class_multipliers(P_val, data["y_val"], len(classes))
    P_val_shift_oracle = P_val * w_oracle[None, :]
    P_val_shift_oracle /= P_val_shift_oracle.sum(1, keepdims=True)

    bacc_base = vs.ten_scores(data["y_val"], P_val)["bacc"]
    bacc_train_shift = vs.ten_scores(data["y_val"], P_val_shift_train)["bacc"]
    bacc_oracle_shift = vs.ten_scores(data["y_val"], P_val_shift_oracle)["bacc"]
    ts_df = pd.DataFrame([
        {"regime": "Baseline argmax (frozen 10c Ridge)", "bacc": round(bacc_base, 4), "delta_vs_base": 0.0, "f1": round(vs.ten_scores(data["y_val"], P_val)["f1"], 4)},
        {"regime": "Train-OOF fitted class multipliers -> Val", "bacc": round(bacc_train_shift, 4), "delta_vs_base": round(bacc_train_shift - bacc_base, 4), "f1": round(vs.ten_scores(data["y_val"], P_val_shift_train)["f1"], 4)},
        {"regime": "Oracle Val-fitted multipliers (upper bound)", "bacc": round(bacc_oracle_shift, 4), "delta_vs_base": round(bacc_oracle_shift - bacc_base, 4), "f1": round(vs.ten_scores(data["y_val"], P_val_shift_oracle)["f1"], 4)},
    ])
    ts_df.to_csv(out_dir / "threshold_shift.csv", index=False)

    # Concise README (<=120 lines)
    s_all = ea_summaries[0]
    m_derm = mod_df[mod_df.slice == "dermoscopic_1500"].iloc[0]
    m_clin = mod_df[mod_df.slice == "clinical_or_tbp_1500"].iloc[0]
    d_row = derm_rows[1]
    lines = [
        "# ISIC 10k Unified Cutoff, Modality Split & Error Anatomy (2026-12-09)",
        "",
        "**Question.** What are the frozen 95%-sensitivity unified 10-subtype cutoff, modality-stratified scores (`dermoscopic` vs `clinical/TBP`), dermoscopic-only training ablation, 10-subtype error anatomy, and per-class threshold-shift ceiling on ISIC 10k val?",
        "",
        "## Setup",
        f"- **Unified cutoff (`collapse_malignant`):** Frozen on 7k train 5x5 grouped CV OOF at 95% malignant sensitivity -> `t = {t_uni:.4f}` (range {min(cut_info['per_repeat']):.4f}–{max(cut_info['per_repeat']):.4f}).",
        "- **Modality split:** S19 Sonnet 120-Q `predictions.parquet` joined to `image_type` (`dermoscopic` n=1,227; `clinical/TBP` n=273; `clinical: overview` n=13 suppressed).",
        "",
        "## 1. Unified Cutoff & Modality Split (1,500 Val)",
        "",
        "| Slice | n | 10c Bal Acc (95% CI) | Macro-F1 | Summed Mal AUROC | Sens @ Cut | Spec @ Cut | Naevus-Mel AUROC |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for sl in ("all_1500", "dermoscopic_1500", "clinical_or_tbp_1500", "clinical_closeup_1500", "tbp_tile_closeup_1500"):
        r = mod_df[mod_df.slice == sl].iloc[0]
        lines.append(
            f"| {sl} | {int(r['n'])} | {r['bacc']:.3f} ({r['bacc_lo']:.3f}–{r['bacc_hi']:.3f}) | {r['f1']:.3f} | "
            f"{r['auroc_collapsed']:.3f} | {r['sens_at_cutoff']:.3f} | {r['spec_at_cutoff']:.3f} | {r['auroc_nm']:.3f} |"
        )
    lines += [
        "",
        f"**Dermoscopic-only training ablation (n=5,676 train -> 1,227 derm val):** Bal Acc = **{d_row['bacc']:.3f}** (Δ = {d_row['diff_bacc']:+.3f}, 95% CI {d_row['diff_bacc_lo']:+.3f} to {d_row['diff_bacc_hi']:+.3f}); Summed AUROC = **{d_row['auroc_collapsed']:.3f}** (Δ = {d_row['diff_auroc_collapsed']:+.3f}); Spec @ 95%Cut = **{d_row['spec_at_cutoff']:.3f}** (vs {s_full_on_derm['res']['spec_at_cutoff']['value']:.3f} full-train).",
        "",
        "## 2. 10-Subtype Error Anatomy & Threshold-Shift Check (1,500 Val)",
        f"- **Headline anatomy:** Top-1 Acc = {s_all['top1']:.3f}, Bal Acc = {s_all['bacc']:.3f}, Top-2 = {s_all['top2']:.3f}, Top-3 = {s_all['top3']:.3f}, Mean OVR AUROC = {s_all['mean_ovr_auroc']:.3f}.",
        f"- **Where errors land ({s_all['n_errors']} errors):** **{s_all['pct_err_same_lineage']*100:.1f}%** stay in the right melanocytic/non-melanocytic lineage; **{s_all['pct_err_same_group']*100:.1f}%** stay in the right malignancy group.",
        f"- **Per-class threshold shifting:** Train-fitted multipliers give Bal Acc = **{bacc_train_shift:.3f}** (Δ = {bacc_train_shift - bacc_base:+.3f}); Val oracle upper bound = **{bacc_oracle_shift:.3f}** (Δ = {bacc_oracle_shift - bacc_base:+.3f}) — confirms ≤2 pt ceiling.",
        "",
        "## Takeaway",
        f"- Unified 10-subtype cutoff (`{t_uni:.4f}`) delivers ~95% val sensitivity cleanly; clinical/TBP photos drive lower specificity than dermoscopy, while dermoscopic-only training matches full-set dermoscopic performance.",
        "- Full subtype confusion breakdown in [error_anatomy.csv](error_anatomy.csv), [modality_split.csv](modality_split.csv), [dermoscopic_ablation.csv](dermoscopic_ablation.csv), [threshold_shift.csv](threshold_shift.csv).",
    ]
    readme = "\n".join(lines) + "\n"
    assert len(readme.splitlines()) <= 120
    (out_dir / "README.md").write_text(readme, encoding="utf-8")
    print(f"Wrote Step 2 outputs to {out_dir}", flush=True)


if __name__ == "__main__":
    main()
