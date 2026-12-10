"""Phase 1 Step 3: 'Doubtful No' ablation (7k train -> 1.5k val) + Export Q3_120 draft tags for Nicole's 5-min check."""
import argparse
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import (
    EMBED_DIRS,
    FROZEN_JOBLIB,
    fit_and_eval_10c,
    flatten_summary_rows,
    load_isic10k_train_val,
    load_wide_matrix,
)

# Curated draft tags for all 120 clinical questions in Q3_lasso120_10c:
#   lesion_intrinsic | surrounding_skin_or_context | photo_artefact
CONTEXT_OR_ARTEFACT_TAGS = {
    "DQ207": ("surrounding_skin_or_context", "Conditions ovoid areas on 'dark skin' (skin-tone context)"),
    "DQ212": ("surrounding_skin_or_context", "Acral site + dark skin demographic/anatomic context"),
    "DQ222": ("surrounding_skin_or_context", "Skin undertone (yellow vs red) outside/around lesion"),
    "DQ226": ("lesion_intrinsic", "Angulated lines within lesion (note: often facial/sun-damaged)"),
    "DQ236": ("surrounding_skin_or_context", "Specifies facial skin background + reticular/parallel lines"),
    "DQ249": ("surrounding_skin_or_context", "Anatomic site: heel"),
    "DQ324": ("surrounding_skin_or_context", "Anatomic site: trunk"),
    "DQ326": ("surrounding_skin_or_context", "Anatomic site: back"),
    "DQ340": ("surrounding_skin_or_context", "Body-side / regional distribution across lesions"),
    "DQ345": ("surrounding_skin_or_context", "Multi-lesion context: cafe-au-lait macules visible"),
    "DQ355": ("surrounding_skin_or_context", "Anatomic site + field cancerization: ear helix"),
    "DQ359": ("surrounding_skin_or_context", "Chronic sun damage visible around the lesions"),
    "DQ363": ("surrounding_skin_or_context", "Skin immediately surrounding lesion is erythematous"),
    "DQ364": ("surrounding_skin_or_context", "Patient nevus phenotype: >50 common naevi in image"),
    "DQ367": ("surrounding_skin_or_context", "Background/companion lesion: blue naevus visible"),
    "DQ368": ("surrounding_skin_or_context", "Background/companion lesion: congenital naevus visible"),
    "DQ370": ("surrounding_skin_or_context", "Field naevus phenotype: any naevus >= 5 mm"),
    "DQ373": ("surrounding_skin_or_context", "Ugly duckling comparison across visible naevi"),
    "DQ374": ("surrounding_skin_or_context", "Signature nevus pattern across visible naevi (reticular)"),
    "DQ375": ("surrounding_skin_or_context", "Signature nevus pattern across visible naevi (globular)"),
    "DQ376": ("surrounding_skin_or_context", "Signature nevus pattern across visible naevi (eclipse)"),
    "DQ381": ("surrounding_skin_or_context", "Photoaging / background skin thinning"),
    "DQ383": ("surrounding_skin_or_context", "Photoaging / background dyspigmentation"),
    "DQ384": ("surrounding_skin_or_context", "Background skin freckles"),
    "DQ385": ("surrounding_skin_or_context", "Background skin melasma"),
    "DQ386": ("surrounding_skin_or_context", "Photoaging / citrine yellowish thickened skin"),
    "DQ390": ("surrounding_skin_or_context", "Background solar lentigines"),
    "DQ392": ("surrounding_skin_or_context", "Patient age proxy: grey or white hair visible"),
    "DQ397": ("surrounding_skin_or_context", "Lesion vs surrounding skin b* contrast (depends on background tone)"),
    "DQ410": ("surrounding_skin_or_context", "Explicitly asks about visible demographic / age-related cues"),
    "DQ412": ("surrounding_skin_or_context", "Fairness/skin-tone context: dark skin"),
    "DQ413": ("surrounding_skin_or_context", "Fairness/skin-tone context: uncommon disease on dark skin"),
    "DQ416": ("surrounding_skin_or_context", "Anatomic site: nail or mucosa"),
    "DQ418": ("photo_artefact", "Image/segmentation difficulty: border impossible to delineate"),
    "DQ424": ("surrounding_skin_or_context", "Background skin texture prominence"),
    "DQ476": ("photo_artefact", "Imaging/RGB transform property (simulated narrow-band contrast)"),
    "DQ480": ("surrounding_skin_or_context", "Normal skin epidermal pigmentation heterogeneity"),
    "DQ484": ("surrounding_skin_or_context", "Skin surface roughness / microrelief"),
    "DQ486": ("surrounding_skin_or_context", "Skin surface wrinkles (short wrinkle pitch)"),
}


def export_draft_tags(out_dir: Path, data: dict, X_orig_tr: np.ndarray) -> pd.DataFrame:
    qdf = pd.read_parquet(EMBED_DIRS["sonnet"]["train"] / "questions.parquet").set_index("question_id")
    frozen = joblib.load(FROZEN_JOBLIB)
    coefs = frozen["model"]["clf"].coef_  # [10 x 120]
    l2_norm = np.linalg.norm(coefs, axis=0)
    yes_rate = (X_orig_tr >= 0.5).mean(axis=0)

    rows = []
    for j, qid in enumerate(data["qids_120"]):
        r = qdf.loc[qid]
        tag, rationale = CONTEXT_OR_ARTEFACT_TAGS.get(
            qid, ("lesion_intrinsic", "Intrinsic lesion morphology, colour, border, vascular, or texture cue")
        )
        rows.append({
            "question_id": qid,
            "topic": r["topic"],
            "scope": r["scope"],
            "question_text": r["question"],
            "train_yes_rate": round(float(yes_rate[j]), 4),
            "ridge_coef_l2": round(float(l2_norm[j]), 4),
            "draft_tag": tag,
            "rationale": rationale,
        })
    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "q3_120_lesion_context_draft_tags.csv", index=False)
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-jobs", type=int, default=16)
    ap.add_argument("--run-context-ablation", action="store_true", help="Run ONLY after Nicole approves draft tags CSV")
    args = ap.parse_args()

    out_dir = Path(__file__).resolve().parent
    data = load_isic10k_train_val()

    X_dir_tr, X_dir_val = load_wide_matrix("sonnet", "dir", data)
    X_orig_tr, X_orig_val = load_wide_matrix("sonnet", "orig", data)

    # 1. Export draft tags CSV (always)
    tags_df = export_draft_tags(out_dir, data, X_orig_tr)
    print("Draft tag counts:", tags_df["draft_tag"].value_counts().to_dict(), flush=True)

    # 2. Doubtful-No ablation (4 encodings)
    variants = [
        ("Directional Score (reference)", X_dir_tr, X_dir_val),
        ("Continuous P(yes)", X_orig_tr, X_orig_val),
        ("Binary P(yes) >= 0.5", (X_orig_tr >= 0.5).astype(float), (X_orig_val >= 0.5).astype(float)),
        ("Positive-only max(0, Directional Score)", np.maximum(0.0, X_dir_tr), np.maximum(0.0, X_dir_val)),
    ]
    results = []
    ref_raw = ref_res = None
    for idx, (label, Xtr, Xv) in enumerate(variants):
        res = fit_and_eval_10c(
            label, Xtr, Xv, data,
            solver="lbfgs", log10_C=(-5, 0), n_jobs=args.n_jobs, outer_cv_for_cutoff=False,
            ref_raw=ref_raw,
        )
        if idx == 0:
            ref_raw, ref_res = res["raw"], res["res"]
        results.append(res)

    rows = []
    for r in results:
        rows.extend(flatten_summary_rows(r, ref_res=ref_res if r["raw"] is not ref_raw else None))
    dn_df = pd.DataFrame(rows)
    dn_df.to_csv(out_dir / "doubtful_no_ablation.csv", index=False)

    # Optional context ablation (only if explicitly requested after Nicole's review)
    if args.run_context_ablation:
        reviewed = pd.read_csv(out_dir / "q3_120_lesion_context_draft_tags.csv").set_index("question_id")
        qids = data["qids_120"]
        les_idx = [i for i, q in enumerate(qids) if reviewed.loc[q, "draft_tag"] == "lesion_intrinsic"]
        ctx_idx = [i for i, q in enumerate(qids) if reviewed.loc[q, "draft_tag"] == "surrounding_skin_or_context"]
        ctx_rows = []
        for lbl, idxs in [(f"Lesion-intrinsic only ({len(les_idx)} Qs)", les_idx), (f"Surrounding-skin/context only ({len(ctx_idx)} Qs)", ctx_idx)]:
            rc = fit_and_eval_10c(lbl, X_dir_tr[:, idxs], X_dir_val[:, idxs], data, solver="lbfgs", log10_C=(-5, 0), n_jobs=args.n_jobs, ref_raw=ref_raw)
            ctx_rows.extend(flatten_summary_rows(rc, ref_res=ref_res))
        pd.DataFrame(ctx_rows).to_csv(out_dir / "lesion_vs_context_ablation.csv", index=False)

    # Write concise README (<=120 lines)
    all_df = dn_df[dn_df.subset == "all"]
    un_df = dn_df[dn_df.subset == "unshared"]
    tag_cnts = tags_df["draft_tag"].value_counts().to_dict()
    lines = [
        "# ISIC 10k Interpretability Ablations (2026-12-09)",
        "",
        "**Question.** How much of Sonnet 120-Q's 10-subtype accuracy comes from explicit affirmative detections (`P(yes) >= 0.5`) vs continuous graded doubt among 'no' answers (`Directional Score`, `P(yes)`) vs lesion-intrinsic vs surrounding-skin cues?",
        "",
        "## Setup",
        "- **Doubtful-No ablation:** Identical patient-grouped 10-subtype Ridge on 7,000 train -> 1,500 val (and 1,104 unshared), 1,000 patient-bootstrap CIs.",
        f"- **Lesion vs context tags:** Exported 120 draft tags (`lesion_intrinsic`: {tag_cnts.get('lesion_intrinsic', 0)}, `surrounding_skin_or_context`: {tag_cnts.get('surrounding_skin_or_context', 0)}, `photo_artefact`: {tag_cnts.get('photo_artefact', 0)}) to [q3_120_lesion_context_draft_tags.csv](q3_120_lesion_context_draft_tags.csv). **Paused before running lesion-only vs context-only Ridge pending Nicole's 5-min tag review.**",
        "",
        "## Results — 'Doubtful No' Ablation (1,500 Val)",
        "",
        "| Feature Encoding | 10c Bal Acc (95% CI) | Macro-F1 | Summed Mal AUROC (95% CI) | Spec @ 95%Cut | Δ Bal Acc vs Dir | Δ AUROC vs Dir |",
        "|---|---|---|---|---|---|---|",
    ]
    for _, r in all_df.iterrows():
        db = f"{r['diff_bacc']:+.3f} ({r['diff_bacc_lo']:+.3f}, {r['diff_bacc_hi']:+.3f})" if pd.notna(r.get("diff_bacc")) else "reference"
        da = f"{r['diff_auroc_collapsed']:+.3f} ({r['diff_auroc_collapsed_lo']:+.3f}, {r['diff_auroc_collapsed_hi']:+.3f})" if pd.notna(r.get("diff_auroc_collapsed")) else "reference"
        lines.append(
            f"| {r['model']} | {r['bacc']:.3f} ({r['bacc_lo']:.3f}–{r['bacc_hi']:.3f}) | {r['f1']:.3f} | "
            f"{r['auroc_collapsed']:.3f} ({r['auroc_collapsed_lo']:.3f}–{r['auroc_collapsed_hi']:.3f}) | "
            f"{r['spec_at_cutoff']:.3f} | {db} | {da} |"
        )
    lines += [
        "",
        "## Results — 1,104 Patient-Disjoint Val",
        "",
        "| Feature Encoding | 10c Bal Acc (95% CI) | Summed Mal AUROC (95% CI) | Δ Bal Acc vs Dir |",
        "|---|---|---|---|",
    ]
    for _, r in un_df.iterrows():
        db = f"{r['diff_bacc']:+.3f} ({r['diff_bacc_lo']:+.3f}, {r['diff_bacc_hi']:+.3f})" if pd.notna(r.get("diff_bacc")) else "reference"
        lines.append(
            f"| {r['model']} | {r['bacc']:.3f} ({r['bacc_lo']:.3f}–{r['bacc_hi']:.3f}) | "
            f"{r['auroc_collapsed']:.3f} ({r['auroc_collapsed_lo']:.3f}–{r['auroc_collapsed_hi']:.3f}) | {db} |"
        )
    lines += [
        "",
        "## Next Step",
        "- Once Nicole reviews `q3_120_lesion_context_draft_tags.csv`, run `python reports/2026-12-09_isic10k_interpretability_ablations/run_interpretability.py --run-context-ablation`.",
    ]
    readme = "\n".join(lines) + "\n"
    assert len(readme.splitlines()) <= 120
    (out_dir / "README.md").write_text(readme, encoding="utf-8")
    print(f"Wrote Step 3 outputs to {out_dir}", flush=True)


if __name__ == "__main__":
    main()
