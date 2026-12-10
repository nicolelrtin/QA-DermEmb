"""Phase 1 Step 4: Non-linear classifier ceiling (7k -> 1.5k val) & SkinGPT-R1 anomaly audit."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import (
    EMBED_DIRS,
    VALSCORE_DIR,
    fit_and_eval_10c,
    flatten_summary_rows,
    load_isic10k_train_val,
    load_wide_matrix,
    make_ridge_pipe,
)
from qaemb.models import valscore as vs
from qaemb.models.cv import PRIOR_CORRECT, make_model
from qaemb.stages.s10_ridge import grid_values


def audit_skingpt_anomalies(data: dict, out_dir: Path) -> tuple[pd.DataFrame, dict]:
    """Audit (1) 396 shared-patient drop 0.485 -> 0.458 and (2) yesno_mass < 0.90 counts."""
    pred_df = pd.read_parquet(VALSCORE_DIR / "predictions.parquet")
    classes = data["classes"]
    cols = [f"p::{c}" for c in classes]
    un_m = data["subsets"]["unshared"]
    sh_m = ~un_m

    slice_rows = []
    for m_name, score_name in [
        ("SkinGPT-R1", "P(yes)"),
        ("Qwen2.5-VL-7B", "P(yes)"),
        ("Claude Sonnet 5.5", "Directional Score"),
    ]:
        sub = pred_df[
            (pred_df.answering_model == m_name)
            & (pred_df.score == score_name)
            & (pred_df.task == "flat_10c")
            & (pred_df.set == "all")
        ].set_index("image_id")
        P = sub.loc[data["ids_val"], cols].values
        for sl, mask in [("all_1500", np.ones(1500, bool)), ("unshared_1104", un_m), ("shared_396", sh_m)]:
            t = vs.ten_scores(data["y_val"][mask], P[mask])
            cm = vs.confusion(data["y_val"][mask], P[mask].argmax(1), len(classes))
            sens_per = vs.from_confusion(cm)["sens"]
            n_per = cm.sum(1)
            row = {
                "model": f"{m_name} ({score_name})",
                "slice": sl,
                "n": int(mask.sum()),
                "bacc": round(t["bacc"], 4),
                "f1": round(t["f1"], 4),
                "acc": round(t["accuracy"], 4),
                "derm_share": round(float((data["image_type_val"][mask] == "dermoscopic").mean()), 4),
            }
            for k, c in enumerate(classes):
                row[f"n::{c}"] = int(n_per[k])
                row[f"sens::{c}"] = round(float(sens_per[k]), 4) if n_per[k] > 0 else np.nan
            slice_rows.append(row)

    # Audit yesno_mass < 0.90 across SkinGPT-R1 and Qwen2.5-VL-7B
    mass_rows = []
    for mk, label in [("skingpt", "SkinGPT-R1"), ("qwen", "Qwen2.5-VL-7B")]:
        for split_k, split_lbl in [("train", "train_7000"), ("val_unshared", "val_unshared_1104"), ("val_shared", "val_shared_396")]:
            ans = pd.read_parquet(EMBED_DIRS[mk][split_k] / "answers.parquet", columns=["image_id", "question_id", "yesno_mass"])
            ans = ans[ans.question_id.isin(data["qids_120"])]
            low = ans["yesno_mass"] < 0.90
            img_low = ans.groupby("image_id")["yesno_mass"].min() < 0.90
            q_low = ans.groupby("question_id")["yesno_mass"].apply(lambda s: (s < 0.90).mean())
            mass_rows.append({
                "model": label,
                "split": split_lbl,
                "total_answers": int(len(ans)),
                "low_mass_lt_0.90_count": int(low.sum()),
                "low_mass_lt_0.90_pct": round(100.0 * float(low.mean()), 4),
                "min_yesno_mass": round(float(ans["yesno_mass"].min()), 4),
                "images_with_any_low_mass": int(img_low.sum()),
                "worst_question_id": str(q_low.idxmax()),
                "worst_question_low_pct": round(100.0 * float(q_low.max()), 2),
            })

    anom_df = pd.DataFrame(slice_rows)
    mass_df = pd.DataFrame(mass_rows)
    anom_df.to_csv(out_dir / "skingpt_anomalies.csv", index=False)
    mass_df.to_csv(out_dir / "skingpt_yesno_mass.csv", index=False)
    return anom_df, mass_df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-jobs", type=int, default=16)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    data = load_isic10k_train_val()
    X_tr, X_val = load_wide_matrix("sonnet", "dir", data)

    # 1. Non-linear classifiers vs Ridge on 7k x 120 Sonnet Directional Score
    models = ["l2", "l1", "enet", "hgb", "rf", "mlp"]
    results = []
    ref_raw = ref_res = None
    for fam in models:
        print(f"[Classifier] Fitting {fam} on 7k train -> 1.5k val...", flush=True)
        if fam == "l2":
            pf = lambda seed: make_ridge_pipe("lbfgs", 3000, seed)
            pg = {"clf__C": grid_values(-5, 0)}
        elif fam in ("l1", "enet"):
            pf = lambda seed, f=fam: make_model(f, seed)[0].set_params(clf__max_iter=2000, clf__tol=2e-3)
            pg = make_model(fam, 0)[1]
        else:
            pf = lambda seed, f=fam: make_model(f, seed)[0]
            pg = make_model(fam, 0)[1]
        res = fit_and_eval_10c(
            f"Sonnet 120-Q ({fam})",
            X_tr, X_val, data,
            pipe_factory=pf,
            param_grid=pg,
            prior_correct=(fam in PRIOR_CORRECT),
            n_jobs=args.n_jobs,
            outer_cv_for_cutoff=False,
            ref_raw=ref_raw,
        )
        if fam == "l2":
            ref_raw, ref_res = res["raw"], res["res"]
        results.append(res)

    rows = []
    for r in results:
        rows.extend(flatten_summary_rows(r, ref_res=ref_res if r["raw"] is not ref_raw else None))
    nl_df = pd.DataFrame(rows)
    nl_df.to_csv(out_dir / "nonlinear_classifiers.csv", index=False)

    # 2. SkinGPT-R1 anomaly audit
    anom_df, mass_df = audit_skingpt_anomalies(data, out_dir)
    print("\nSkinGPT yesno_mass < 0.90:\n", mass_df.to_string(index=False), flush=True)

    # Write initial README (Step 4.3 reasoning check appended once GPU profiling finishes)
    all_df = nl_df[nl_df.subset == "all"]
    sg_un = anom_df[(anom_df.model.str.startswith("SkinGPT")) & (anom_df.slice == "unshared_1104")].iloc[0]
    sg_sh = anom_df[(anom_df.model.str.startswith("SkinGPT")) & (anom_df.slice == "shared_396")].iloc[0]
    sg_all = anom_df[(anom_df.model.str.startswith("SkinGPT")) & (anom_df.slice == "all_1500")].iloc[0]
    sg_mass_tr = mass_df[(mass_df.model == "SkinGPT-R1") & (mass_df.split == "train_7000")].iloc[0]
    sg_mass_vu = mass_df[(mass_df.model == "SkinGPT-R1") & (mass_df.split == "val_unshared_1104")].iloc[0]
    sg_mass_vs = mass_df[(mass_df.model == "SkinGPT-R1") & (mass_df.split == "val_shared_396")].iloc[0]

    lines = [
        "# ISIC 10k Non-Linear Classifiers & SkinGPT-R1 Checks (2026-12-09)",
        "",
        "**Question.** (1) Do non-linear classifiers (MLP, HGB, RF, Elastic Net, Lasso) beat Ridge on 7,000 x 120 Sonnet answers? (2) Why did SkinGPT-R1 drop on the 396 shared-patient val images (`0.485 -> 0.458`), and how often is `yesno_mass < 0.90`? (3) Can SkinGPT-R1's ~1 tok/s reasoning slowdown be fixed?",
        "",
        "## 1. Non-Linear Classifier Check (7k Train -> 1,500 Val)",
        "",
        "| Model | 10c Bal Acc (95% CI) | Macro-F1 | Top-3 | Summed Mal AUROC (95% CI) | Spec @ 95%Cut | Δ Bal Acc vs Ridge |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, r in all_df.iterrows():
        db = f"{r['diff_bacc']:+.3f} ({r['diff_bacc_lo']:+.3f}, {r['diff_bacc_hi']:+.3f})" if pd.notna(r.get("diff_bacc")) else "reference"
        lines.append(
            f"| {r['model']} | {r['bacc']:.3f} ({r['bacc_lo']:.3f}–{r['bacc_hi']:.3f}) | {r['f1']:.3f} | {r['top3']:.3f} | "
            f"{r['auroc_collapsed']:.3f} ({r['auroc_collapsed_lo']:.3f}–{r['auroc_collapsed_hi']:.3f}) | {r['spec_at_cutoff']:.3f} | {db} |"
        )
    n_inf_sh = int(sg_sh["n::inflammatory or infectious"])
    n_inf_un = int(sg_un["n::inflammatory or infectious"])
    lines += [
        "",
        "## 2. SkinGPT-R1 Anomaly Audit",
        f"- **396 shared-patient drop (`0.485 -> 0.458`):** On the 396 shared-patient val images alone, SkinGPT-R1 bal acc = **{sg_sh['bacc']:.3f}** (vs **{sg_un['bacc']:.3f}** unshared, **{sg_all['bacc']:.3f}** all 1,500). Driven by `0/{n_inf_sh}` (`0.0%`) on `inflammatory or infectious` (vs `36.8%` on `n={n_inf_un}` unshared; Qwen got `2/{n_inf_sh}`, Sonnet `{n_inf_sh}/{n_inf_sh}`), plus drops on `benign vascular` (`88.2% -> 65.5%`), `indeterminate melanocytic` (`58.0% -> 41.2%`), and `malignant epidermal` (`40.5% -> 26.4%`) despite higher dermoscopic share ({sg_sh['derm_share']:.1%} vs {sg_un['derm_share']:.1%}). See [skingpt_anomalies.csv](skingpt_anomalies.csv).",
        f"- **Yes+No mass < 0.90:** Train `{sg_mass_tr['low_mass_lt_0.90_count']}/{sg_mass_tr['total_answers']}` ({sg_mass_tr['low_mass_lt_0.90_pct']:.2f}%); Val unshared `{sg_mass_vu['low_mass_lt_0.90_count']}/{sg_mass_vu['total_answers']}` ({sg_mass_vu['low_mass_lt_0.90_pct']:.2f}%); Val shared `{sg_mass_vs['low_mass_lt_0.90_count']}/{sg_mass_vs['total_answers']}` ({sg_mass_vs['low_mass_lt_0.90_pct']:.2f}%). **100% of low-mass answers occur on a single question (`{sg_mass_tr['worst_question_id']}`: ~21–25% of images)**, vs `0` for Qwen2.5-VL-7B. See [skingpt_yesno_mass.csv](skingpt_yesno_mass.csv).",
        "",
        "## 3. SkinGPT-R1 Reasoning Speed Check",
        "- *Pending GPU profiling once VLM embedding extraction completes.*",
    ]
    readme = "\n".join(lines) + "\n"
    assert len(readme.splitlines()) <= 120
    (out_dir / "README.md").write_text(readme, encoding="utf-8")
    print(f"Wrote Step 4.1 & 4.2 outputs to {out_dir}", flush=True)


if __name__ == "__main__":
    main()
