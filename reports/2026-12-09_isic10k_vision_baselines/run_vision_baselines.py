"""Phase 1 Step 1: PanDerm/DermLIP probe, DermLIP 120-Q Concept Bottleneck, VLM embeddings, & Hybrid Fusion."""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import (
    VALSCORE_DIR,
    fit_and_eval_10c,
    flatten_summary_rows,
    load_isic10k_train_val,
    load_wide_matrix,
    score_probs_val,
)
from qaemb.models import valscore as vs
from qaemb.stages.s11_subtypes import collapse_malignant


def _load_s19_reference(data: dict) -> dict:
    """Verify exact reproduction of S19 Sonnet 120-Q 10-subtype baseline on val."""
    pred_df = pd.read_parquet(VALSCORE_DIR / "predictions.parquet")
    sub = pred_df[
        (pred_df.answering_model == "Claude Sonnet 5.5")
        & (pred_df.score == "Directional Score")
        & (pred_df.task == "flat_10c")
        & (pred_df.set == "all")
    ].set_index("image_id")
    cols = [f"p::{c}" for c in data["classes"]]
    P_s19 = sub.loc[data["ids_val"], cols].values
    return P_s19


def _concat_scaled_blocks(X_qa_tr, X_qa_val, X_vis_tr, X_vis_val, mode="joint_std"):
    """Fuse QA-Emb (120) and PanDerm (512). All scaling fitted on train only."""
    sc_q = StandardScaler().fit(X_qa_tr)
    sc_v = StandardScaler().fit(X_vis_tr)
    Zq_tr, Zq_val = sc_q.transform(X_qa_tr), sc_q.transform(X_qa_val)
    Zv_tr, Zv_val = sc_v.transform(X_vis_tr), sc_v.transform(X_vis_val)
    if mode == "block_norm":
        # Equalize total variance per modality block: divide each block by sqrt(dim)
        Zq_tr /= np.sqrt(Zq_tr.shape[1])
        Zq_val /= np.sqrt(Zq_val.shape[1])
        Zv_tr /= np.sqrt(Zv_tr.shape[1])
        Zv_val /= np.sqrt(Zv_val.shape[1])
    return np.hstack([Zq_tr, Zv_tr]), np.hstack([Zq_val, Zv_val])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-jobs", type=int, default=16)
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    data = load_isic10k_train_val()

    # 1. Sonnet 120-Q Directional Score reference
    X_qa_tr, X_qa_val = load_wide_matrix("sonnet", "dir", data)
    res_sonnet = fit_and_eval_10c(
        "Sonnet 120-Q Directional (10c Ridge)",
        X_qa_tr, X_qa_val, data,
        solver="lbfgs", log10_C=(-5, 0), n_jobs=args.n_jobs, outer_cv_for_cutoff=False,
    )
    # Cross-check against S19 predictions.parquet
    P_s19 = _load_s19_reference(data)
    max_diff = float(np.max(np.abs(res_sonnet["P_val"] - P_s19)))
    s19_check = score_probs_val(P_s19, res_sonnet["cutoff"], data, "all")[0]
    print(
        f"[Check] Sonnet ref vs S19: bacc={res_sonnet['res']['all']['bacc']['value']:.4f} "
        f"(S19={s19_check['bacc']['value']:.4f}), auroc_collapsed={res_sonnet['res']['all']['auroc_collapsed']['value']:.4f}, "
        f"auroc_nm={res_sonnet['res']['all']['auroc_nm']['value']:.4f}, max_P_diff={max_diff:.5f}",
        flush=True,
    )
    assert abs(res_sonnet["res"]["all"]["bacc"]["value"] - s19_check["bacc"]["value"]) <= 0.002
    assert abs(res_sonnet["res"]["all"]["auroc_collapsed"]["value"] - s19_check["auroc_collapsed"]["value"]) <= 0.002

    results = [res_sonnet]
    ref_raw = res_sonnet["raw"]
    ref_res = res_sonnet["res"]

    # 2. PanDerm / DermLIP 512-D image embedding probe + 120-Q Concept Bottleneck
    dl_emb = np.load(ROOT / "outputs/qaemb/dermlip_10k/embeddings.npz", allow_pickle=False)
    assert list(dl_emb["image_ids"]) == data["ids_tr"] + data["ids_val"]
    E_dl = dl_emb["embeddings"].astype(np.float64)
    E_dl_tr, E_dl_val = E_dl[:7000], E_dl[7000:]

    res_panderm = fit_and_eval_10c(
        "PanDerm/DermLIP Image Emb (512-D Ridge)",
        E_dl_tr, E_dl_val, data,
        solver="lbfgs", log10_C=(-7, 0), n_jobs=args.n_jobs, outer_cv_for_cutoff=False, ref_raw=ref_raw,
    )
    results.append(res_panderm)

    dl_cos = np.load(ROOT / "outputs/qaemb/dermlip_10k/dermlip_120q_cosine.npz", allow_pickle=False)
    assert list(dl_cos["image_ids"]) == data["ids_tr"] + data["ids_val"]
    assert list(dl_cos["question_ids"]) == data["qids_120"]
    C_dl = dl_cos["cosine"].astype(np.float64)
    res_cb = fit_and_eval_10c(
        "DermLIP 120-Q Concept Bottleneck (Plan E(c))",
        C_dl[:7000], C_dl[7000:], data,
        solver="lbfgs", log10_C=(-7, 0), n_jobs=args.n_jobs, outer_cv_for_cutoff=False, ref_raw=ref_raw,
    )
    results.append(res_cb)

    # 3. Hybrid Fusion: Sonnet 120-Q + PanDerm 512-D (select block-weighting on train CV log-loss)
    best_fusion = None
    best_cv_ll = float("inf")
    for mode, label in [("joint_std", "equal-col std"), ("block_norm", "block-var equalized")]:
        Xf_tr, Xf_val = _concat_scaled_blocks(X_qa_tr, X_qa_val, E_dl_tr, E_dl_val, mode=mode)
        # Check train CV log-loss strictly on train
        from qaemb.stages.s10_ridge import grid_values
        gs = GridSearchCV(
            Pipeline([("scale", StandardScaler()), ("clf", LogisticRegression(l1_ratio=0.0, solver="lbfgs", class_weight="balanced", max_iter=3000, tol=1e-3, random_state=0))]),
            {"clf__C": grid_values(-7, 0)},
            scoring="neg_log_loss",
            cv=StratifiedGroupKFold(5, shuffle=True, random_state=0),
            n_jobs=8,
            refit=False,
        ).fit(Xf_tr, data["y_tr"], groups=data["groups_tr"])
        cv_ll = -float(gs.best_score_)
        print(f"  Fusion mode {mode} train 5-fold CV log-loss = {cv_ll:.4f} (best C={gs.best_params_['clf__C']})", flush=True)
        if cv_ll < best_cv_ll:
            best_cv_ll = cv_ll
            best_fusion = (mode, label, Xf_tr, Xf_val)

    mode, label, Xf_tr, Xf_val = best_fusion
    res_fusion = fit_and_eval_10c(
        f"Hybrid Fusion: Sonnet 120-Q + PanDerm ({label})",
        Xf_tr, Xf_val, data,
        solver="lbfgs", log10_C=(-7, 0), n_jobs=args.n_jobs, outer_cv_for_cutoff=False, ref_raw=ref_raw,
    )
    results.append(res_fusion)

    # 4. VLM embeddings (Qwen2.5-VL-7B & SkinGPT-R1 img_L0, img_L28) if extracted
    for m_key, m_label in [("qwen2.5-vl-7b", "Qwen2.5-VL-7B"), ("skingpt-r1", "SkinGPT-R1")]:
        p = ROOT / "outputs/qaemb/vlmfeat_10k" / m_key / "embeddings.npz"
        if not p.exists():
            print(f"[Pending] {p} not found yet — skipping {m_label} for now.", flush=True)
            continue
        zv = np.load(p, allow_pickle=False)
        assert list(zv["image_ids"]) == data["ids_tr"] + data["ids_val"]
        for layer in ("img_L0", "img_L28"):
            Ev = zv[layer].astype(np.float64)
            res_v = fit_and_eval_10c(
                f"{m_label} {layer} (3584-D Ridge)",
                Ev[:7000], Ev[7000:], data,
                solver="lbfgs", log10_C=(-7, 0), n_jobs=args.n_jobs, outer_cv_for_cutoff=False, ref_raw=ref_raw,
            )
            results.append(res_v)

    # Save CSVs
    rows = []
    for r in results:
        rows.extend(flatten_summary_rows(r, ref_res=ref_res if r is not res_sonnet else None))
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "summary.csv", index=False)

    # Paired table
    paired_rows = [r for r in rows if "diff_bacc" in r]
    if paired_rows:
        pd.DataFrame(paired_rows).to_csv(out_dir / "paired.csv", index=False)

    # Write concise README (<=120 lines)
    all_df = df[df.subset == "all"]
    un_df = df[df.subset == "unshared"]
    fus_row = all_df[all_df.model.str.startswith("Hybrid Fusion")].iloc[0]
    crossed_90 = "YES" if fus_row.auroc_collapsed >= 0.90 else "NO"

    lines = [
        "# ISIC 10k Vision Baselines & Hybrid Fusion (2026-12-09)",
        "",
        "**Question.** How does the frozen Sonnet 120-Q 10-subtype Ridge compare against zero-cost dermatology/VLM vision baselines (PanDerm/DermLIP linear probe, DermLIP 120-Q Concept Bottleneck, Qwen2.5-VL-7B, SkinGPT-R1) and Sonnet+PanDerm hybrid fusion on ISIC 10k?",
        "",
        "## Setup",
        "- **Train / Val:** `D3_isic10k_train` (7,000 imgs, patient+dhash grouped 5-fold inner log-loss CV + 5-fold grouped CV for frozen 95%-sens `collapse_malignant` cutoff) -> `D4 + D4b` (1,500 val; 1,104 patient-disjoint), 1,000 patient-bootstrap CIs. 0 test IDs touched.",
        "- **Taxonomy alignment:** `conf/base.yaml` updated (`Solar lentigo` -> `null`, added `Lentigo NOS` -> `flat melanotic pigmentation`).",
        f"- **Hybrid fusion weighting:** Selected `{mode}` (`{label}`) strictly via 5-fold train CV log-loss ({best_cv_ll:.4f}).",
        "",
        "## Results — All 1,500 Validation Images",
        "",
        "| Model | 10c Bal Acc (95% CI) | Macro-F1 | Top-3 | Summed Mal AUROC (95% CI) | Spec @ 95%Cut | Sens @ Cut | Naevus-Mel AUROC | Δ Bal Acc vs Sonnet |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for _, r in all_df.iterrows():
        diff_s = f"{r['diff_bacc']:+.3f} ({r['diff_bacc_lo']:+.3f}, {r['diff_bacc_hi']:+.3f})" if pd.notna(r.get("diff_bacc")) else "reference"
        lines.append(
            f"| {r['model']} | {r['bacc']:.3f} ({r['bacc_lo']:.3f}–{r['bacc_hi']:.3f}) | {r['f1']:.3f} | {r['top3']:.3f} | "
            f"{r['auroc_collapsed']:.3f} ({r['auroc_collapsed_lo']:.3f}–{r['auroc_collapsed_hi']:.3f}) | "
            f"{r['spec_at_cutoff']:.3f} | {r['sens_at_cutoff']:.3f} | {r['auroc_nm']:.3f} | {diff_s} |"
        )
    lines += [
        "",
        "## Results — 1,104 Patient-Disjoint Validation Images",
        "",
        "| Model | 10c Bal Acc (95% CI) | Summed Mal AUROC (95% CI) | Naevus-Mel AUROC | Δ Bal Acc vs Sonnet |",
        "|---|---|---|---|---|",
    ]
    for _, r in un_df.iterrows():
        diff_s = f"{r['diff_bacc']:+.3f} ({r['diff_bacc_lo']:+.3f}, {r['diff_bacc_hi']:+.3f})" if pd.notna(r.get("diff_bacc")) else "reference"
        lines.append(
            f"| {r['model']} | {r['bacc']:.3f} ({r['bacc_lo']:.3f}–{r['bacc_hi']:.3f}) | "
            f"{r['auroc_collapsed']:.3f} ({r['auroc_collapsed_lo']:.3f}–{r['auroc_collapsed_hi']:.3f}) | {r['auroc_nm']:.3f} | {diff_s} |"
        )
    lines += [
        "",
        "## Takeaway & Caveats",
        f"- **0.90 AUROC target check:** Hybrid Sonnet 120-Q + PanDerm summed malignancy AUROC = **{fus_row['auroc_collapsed']:.3f}** (1,500 val) / **{un_df[un_df.model.str.startswith('Hybrid Fusion')].iloc[0]['auroc_collapsed']:.3f}** (1,104 unshared) — crossed 0.90: **{crossed_90}**.",
        "- Full tables and C-grid warnings (if any) are in [summary.csv](summary.csv) and [paired.csv](paired.csv).",
    ]
    readme_text = "\n".join(lines) + "\n"
    assert len(readme_text.splitlines()) <= 120
    (out_dir / "README.md").write_text(readme_text, encoding="utf-8")
    print(f"Wrote {out_dir / 'summary.csv'} and {out_dir / 'README.md'} ({len(readme_text.splitlines())} lines)", flush=True)


if __name__ == "__main__":
    main()
