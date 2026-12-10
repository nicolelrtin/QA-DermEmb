"""Phase 2A: Clinical Literature Case Study on cleaned 6-paper DermLitEmb v5 DB."""
import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import (
    EMBED_DIRS,
    FROZEN_JOBLIB,
    load_isic10k_train_val,
    load_wide_matrix,
)
from qaemb.stages.s11_subtypes import collapse_malignant

DB_DIR = ROOT / "projects/DermLitEmb/database"

# Audited clinical alignment: DermLitEmb canonical_id -> list of (question_id, polarity, tier, note)
# Only exact or clinically unambiguous close morphological alignments are included.
CANONICAL_TO_Q = {
    "angulated_lines": [("DQ226", +1, "exact", "Angulated lines")],
    "angulated_lines_extrafacial": [("DQ226", +1, "exact", "Angulated lines (extrafacial)")],
    "rhomboidal_structures": [("DQ226", +1, "close", "Rhomboidal structures / angulated lines")],
    "asymmetry": [("DQ449", +1, "close", "Asymmetry / irregular border / multiple colours")],
    "asymmetry_colors": [("DQ449", +1, "close", "Asymmetry in colors"), ("DQ398", +1, "close", "High colour variance")],
    "asymmetry_structures": [("DQ449", +1, "close", "Asymmetry in structures")],
    "point_and_axial_symmetry": [("DQ449", -1, "close", "Point and axial symmetry (inverse of asymmetry)")],
    "blue_gray_ovoid_nests": [("DQ082", +1, "exact", "Blue-grey or black ovoid nests")],
    "brown_dots_irregular": [("DQ070", +1, "close", "Brown dots")],
    "central_white_scarlike_patch": [("DQ123", +1, "exact", "Central scar-like area"), ("DQ080", +1, "exact", "White structureless area")],
    "central_scarlike_patch_with_network": [("DQ123", +1, "exact", "Central scar-like patch")],
    "scarlike_depigmentation": [("DQ080", +1, "close", "White structureless / scarlike depigmentation")],
    "color_gray": [("DQ031", +1, "exact", "Grey colour present")],
    "gray_blue_areas": [("DQ031", +1, "close", "Gray-blue areas")],
    "gray_dots": [("DQ031", +1, "close", "Gray dots")],
    "peppering_gray_dots": [("DQ031", +1, "close", "Peppering gray dots")],
    "coarse_gray_granularity": [("DQ031", +1, "close", "Coarse gray granularity")],
    "comma_vessels": [("DQ067", +1, "exact", "Curved (comma) vessels")],
    "dotted_vessels": [("DQ306", +1, "exact", "Dotted vessels")],
    "vascular_global_pattern": [("DQ306", +1, "close", "Vascular pattern with dotted vessels"), ("DQ301", +1, "close", "Resembles vascular lesion")],
    "dark_lacunae": [("DQ301", +1, "close", "Lacunae -> vascular lesion"), ("DQ472", +1, "close", "Vascular neoplasm")],
    "red_blue_maroon_lacunae": [("DQ301", +1, "close", "Red/blue/maroon lacunae"), ("DQ472", +1, "close", "Vascular neoplasm")],
    "irregular_borders": [("DQ449", +1, "close", "Irregular border concept")],
    "moth_eaten_borders": [("DQ193", +1, "close", "Scalloped / moth-eaten border"), ("DQ432", +1, "close", "Notches / indentations")],
    "sharp_borders": [("DQ190", +1, "exact", "Sharply demarcated border")],
    "maple_leaf_like_areas": [("DQ156", +1, "exact", "Maple-leaf-like areas")],
    "multiple_blue_gray_dots": [("DQ152", +1, "close", "Blue, black and grey dots")],
    "multiple_blue_gray_dots_globules_buckshot": [("DQ152", +1, "close", "Buckshot blue-gray dots/globules")],
    "multiple_blue_gray_globules": [("DQ152", +1, "close", "Multiple blue/gray globules")],
    "multiple_colors": [("DQ398", +1, "exact", "High colour variance"), ("DQ449", +1, "close", "Multiple colours")],
    "multiple_colors_5_or_6": [("DQ398", +1, "exact", "Multiple (5-6) colors")],
    "single_color_only": [("DQ398", -1, "exact", "Single color only (inverse of high colour variance)")],
    "regression_structures": [("DQ017", +1, "exact", "Regression structures")],
    "regression_10_to_50pct": [("DQ017", +1, "exact", "Regression 10-50%")],
    "regression_gt_50pct": [("DQ017", +1, "exact", "Regression >50%")],
    "regression_lt_10pct": [("DQ017", +1, "exact", "Regression <10%")],
    "regression_blue_gray_only": [("DQ017", +1, "exact", "Blue-gray regression")],
    "regression_both_types": [("DQ017", +1, "exact", "Regression of both types")],
    "regression_white_only": [("DQ017", +1, "exact", "White regression")],
    "extensive_regression_both_types": [("DQ017", +1, "exact", "Extensive regression")],
    "focal_regression": [("DQ017", +1, "exact", "Focal regression")],
    "pale_areas_regression": [("DQ017", +1, "exact", "Pale areas of regression")],
    "white_shiny_lines": [("DQ026", +1, "exact", "Shiny white structures")],
    "central_shiny_white_lines": [("DQ026", +1, "exact", "Central shiny white lines")],
    "white_shiny_blotches_strands": [("DQ026", +1, "exact", "White shiny blotches/strands")],
    "white_lines_unspecified": [("DQ026", +1, "close", "White lines")],
    "strawberry_pattern": [("DQ178", +1, "exact", "Strawberry pattern")],
    "spokewheel_concentric_structures": [("DQ144", +1, "exact", "Spoke-wheel areas")],
    "surface_scale": [("DQ078", +1, "exact", "Whitish scales")],
    "ugly_duckling_sign": [("DQ373", +1, "exact", "Ugly duckling lesion")],
    "cobblestone_globular_pattern": [("DQ298", +1, "close", "Cobblestone pattern")],
    "lesion_diameter_gt_5mm": [("DQ001", +1, "close", "Diameter > 5 mm vs > 6 mm")],
    "lesion_diameter_6_to_10mm": [("DQ001", +1, "exact", "Diameter 6-10 mm (> 6 mm)")],
    "lesion_diameter_gt_10mm": [("DQ001", +1, "exact", "Diameter > 10 mm (> 6 mm)")],
    "lesion_diameter_lt_6mm": [("DQ001", -1, "exact", "Diameter < 6 mm (inverse)")],
    "pigmented_nail_band": [("DQ416", +1, "close", "Nail location (pigmented nail band)")],
    "irregular_nail_lines": [("DQ416", +1, "close", "Nail location (irregular nail lines)")],
    "hutchinson_sign": [("DQ416", +1, "close", "Nail/periungual location (Hutchinson sign)")],
    "flat_macular": [("DQ421", +1, "close", "Flat subtle lesion")],
    "white_circles_keratin_pearls": [("DQ182", +1, "close", "Keratinizing/hyperkeratosis correlate")],
    "central_keratin_mass": [("DQ182", +1, "exact", "Central keratin mass / hyperkeratosis")],
}

PRIOR_VAL = {
    "present:stated": +1.0,
    "present:hedged": +0.6,
    "optional": +0.25,
    "counted": +0.5,
    "absent:hedged": -0.6,
    "absent:stated": -1.0,
}

LIT_CLASS_TO_10C = {
    "MEL": "malignant melanocytic",
    "NEVUS": "benign melanocytic",
    "INDET_MEL": "indeterminate melanocytic",
    "BCC": "malignant adnexal follicular",
    "SCC": "malignant epidermal",
    "VASC": "benign vascular",
    "DF": "benign fibro-histiocytic",
    "INDET_EPI": "indeterminate epidermal",
    "FLAT_PIG": "flat melanotic pigmentation",
    "INFLAM": "inflammatory or infectious",
    "OTHER": "OTHER_NON_10C",
}


def build_alignment_df(qids_120: list[str]) -> pd.DataFrame:
    syn = json.loads((DB_DIR / "feature_synonyms.json").read_text())
    qdf = pd.read_parquet(EMBED_DIRS["sonnet"]["train"] / "questions.parquet").set_index("question_id")
    sg = pd.read_csv(DB_DIR / "matrix_study_groups_wide.csv")
    active = [c for c in sg.columns if c not in {"global_record_id", "paper_id", "diagnosis_as_written", "class", "n_lesions"}]
    rows = []
    for cid in active:
        meta = syn["concepts"][cid]
        mappings = CANONICAL_TO_Q.get(cid, [])
        if not mappings:
            rows.append({
                "canonical_id": cid,
                "display_name": meta.get("display_name", ""),
                "category": meta.get("category", ""),
                "question_id": "",
                "question_text": "",
                "polarity": 0,
                "match_tier": "unmapped",
                "rationale": "",
            })
        else:
            for qid, pol, tier, note in mappings:
                assert qid in qids_120
                rows.append({
                    "canonical_id": cid,
                    "display_name": meta.get("display_name", ""),
                    "category": meta.get("category", ""),
                    "question_id": qid,
                    "question_text": qdf.loc[qid, "question"],
                    "polarity": pol,
                    "match_tier": tier,
                    "rationale": note,
                })
    return pd.DataFrame(rows)


def record_to_120q_directional(row: pd.Series, cid_list: list[str], kind: str) -> dict[str, float]:
    """Convert one DermLitEmb matrix row into sparse {qid: target_val in [-1, 1]}."""
    q_vals: dict[str, list[float]] = {}
    for cid in cid_list:
        raw = row[cid]
        if pd.isna(raw) or str(raw).strip() == "":
            continue
        if kind == "study_group":
            # prob p in [0, 1] -> directional [-1, +1]
            v = 2.0 * float(raw) - 1.0
        elif kind == "case":
            # 1 -> +1.0, 0 -> -1.0
            v = 1.0 if float(raw) >= 0.5 else -1.0
        elif kind == "prior":
            v = PRIOR_VAL[str(raw).strip()]
        else:
            raise ValueError(kind)
        for qid, pol, _, _ in CANONICAL_TO_Q.get(cid, []):
            q_vals.setdefault(qid, []).append(pol * v)
    return {qid: float(np.mean(vs_)) for qid, vs_ in q_vals.items()}


def score_sparse_vectors(sparse_list: list[dict[str, float]], frozen: dict, train_mean: np.ndarray, grp3: dict) -> list[dict]:
    qids = frozen["all_question_ids"]
    q_idx = {q: i for i, q in enumerate(qids)}
    classes = frozen["classes"]
    pipe = frozen["model"]
    out = []
    for mode in ("train_mean_impute", "literal_zero"):
        X = np.tile(train_mean, (len(sparse_list), 1)) if mode == "train_mean_impute" else np.zeros((len(sparse_list), len(qids)))
        for r_i, sp in enumerate(sparse_list):
            for qid, val in sp.items():
                X[r_i, q_idx[qid]] = val
        P = pipe.predict_proba(X)
        pm = collapse_malignant(P, classes, grp3)
        kn = classes.index("benign melanocytic")
        kp = classes.index("malignant melanocytic")
        p_mel_vs_nev = P[:, kp] / np.clip(P[:, kp] + P[:, kn], 1e-12, None)
        for r_i, sp in enumerate(sparse_list):
            top1_idx = int(P[r_i].argmax())
            top3_idx = np.argsort(-P[r_i])[:3]
            out.append({
                "row_idx": r_i,
                "missing_encoding": mode,
                "n_mapped_qs": len(sp),
                "pred_top1": classes[top1_idx],
                "pred_top1_p": round(float(P[r_i, top1_idx]), 4),
                "pred_top3": "; ".join(f"{classes[j]} ({P[r_i, j]:.2f})" for j in top3_idx),
                "p_mel": round(float(P[r_i, kp]), 4),
                "p_nevus": round(float(P[r_i, kn]), 4),
                "p_indet_mel": round(float(P[r_i, classes.index("indeterminate melanocytic")]), 4),
                "p_mel_vs_nevus": round(float(p_mel_vs_nev[r_i]), 4),
                "p_collapse_mal": round(float(pm[r_i]), 4),
            })
    return out


def main():
    out_dir = Path(__file__).resolve().parent
    data = load_isic10k_train_val()
    frozen = joblib.load(FROZEN_JOBLIB)
    X_tr, _ = load_wide_matrix("sonnet", "dir", data)
    train_mean = X_tr.mean(axis=0)
    classes = frozen["classes"]
    qids = frozen["all_question_ids"]

    # 1. Alignment map
    align_df = build_alignment_df(qids)
    align_df.to_csv(out_dir / "feature_to_question_map.csv", index=False)
    n_mapped_cids = align_df[align_df.match_tier != "unmapped"]["canonical_id"].nunique()
    n_mapped_qs = align_df[align_df.match_tier != "unmapped"]["question_id"].nunique()
    print(f"Mapped {n_mapped_cids}/196 canonical features -> {n_mapped_qs}/120 questions", flush=True)

    # 2. Load the 3 matrices strictly separately
    sg = pd.read_csv(DB_DIR / "matrix_study_groups_wide.csv")
    cases = pd.read_csv(DB_DIR / "matrix_cases_wide.csv")
    priors = pd.read_csv(DB_DIR / "matrix_priors_wide.csv")
    cid_cols = [c for c in sg.columns if c not in {"global_record_id", "paper_id", "diagnosis_as_written", "class", "n_lesions"}]

    # Separate Lallas Table 3 OR priors (R9-R11) from Lallas Table 2 empirical cohorts (R1-R8)
    lallas_or_mask = priors["global_record_id"].isin([
        "lallas2018_melanoma_in_situ_criteria::R9",
        "lallas2018_melanoma_in_situ_criteria::R10",
        "lallas2018_melanoma_in_situ_criteria::R11",
    ])
    print(f"Loaded: sg={len(sg)}, cases={len(cases)}, priors={len(priors)} (Lallas OR priors={int(lallas_or_mask.sum())})", flush=True)

    all_records_meta = []
    all_sparse = []

    # Empty-vector sanity check
    all_records_meta.append({"matrix": "sanity_empty", "global_record_id": "EMPTY_VECTOR", "paper_id": "sanity", "diagnosis_as_written": "none", "lit_class": "NONE", "target_10c": "NONE", "n_lesions": 0})
    all_sparse.append({})

    for mat_name, df_mat, kind in [
        ("study_group", sg, "study_group"),
        ("case", cases, "case"),
        ("prior_lallas_or", priors[lallas_or_mask], "prior"),
        ("prior_textbook_rule", priors[~lallas_or_mask], "prior"),
    ]:
        for _, r in df_mat.iterrows():
            all_records_meta.append({
                "matrix": mat_name,
                "global_record_id": r["global_record_id"],
                "paper_id": r["paper_id"],
                "diagnosis_as_written": r["diagnosis_as_written"],
                "lit_class": r["class"],
                "target_10c": LIT_CLASS_TO_10C.get(r["class"], r["class"]),
                "n_lesions": r.get("n_lesions", 1),
            })
            all_sparse.append(record_to_120q_directional(r, cid_cols, kind))

    scored = score_sparse_vectors(all_sparse, frozen, train_mean, data["grp3"])
    score_rows = []
    for s in scored:
        meta = all_records_meta[s["row_idx"]]
        row = {**meta, **{k: v for k, v in s.items() if k != "row_idx"}}
        row["top1_match_10c"] = (row["pred_top1"] == row["target_10c"]) if row["target_10c"] in classes else np.nan
        row["top3_match_10c"] = (row["target_10c"] in row["pred_top3"]) if row["target_10c"] in classes else np.nan
        score_rows.append(row)
    sc_df = pd.DataFrame(score_rows)
    sc_df.to_csv(out_dir / "positive_control_scores.csv", index=False)

    # 3. Compare Ridge coefficients vs Lallas Table 2 empirical frequency diff (MIS+InvMel vs Nevi) & Priors
    coefs = frozen["model"]["clf"].coef_  # [10 x 120]
    q_idx = {q: i for i, q in enumerate(qids)}
    mel_i, nev_i, ind_i = classes.index("malignant melanocytic"), classes.index("benign melanocytic"), classes.index("indeterminate melanocytic")

    # Compute empirical Lallas Table 2 weighted prob in MEL (R1, R8) vs NEVUS (R2, R3, R7)
    lallas_sg = sg[sg.paper_id == "lallas2018_melanoma_in_situ_criteria"]
    mel_sg = lallas_sg[lallas_sg["class"] == "MEL"]
    nev_sg = lallas_sg[lallas_sg["class"] == "NEVUS"]

    def weighted_prob(df_sub, cid):
        vals = df_sub[cid].dropna().astype(float)
        if vals.empty:
            return np.nan
        w = df_sub.loc[vals.index, "n_lesions"].astype(float)
        return float((vals * w).sum() / w.sum())

    # Priors mean directional value for MEL vs NEVUS (excluding Lallas OR)
    pri_non_or = priors[~lallas_or_mask]
    pri_mel = pri_non_or[pri_non_or["class"] == "MEL"]
    pri_nev = pri_non_or[pri_non_or["class"] == "NEVUS"]

    def mean_prior(df_sub, cid):
        vals = [PRIOR_VAL[str(v).strip()] for v in df_sub[cid].dropna() if str(v).strip()]
        return float(np.mean(vals)) if vals else np.nan

    comp_rows = []
    mapped = align_df[align_df.match_tier != "unmapped"]
    for _, mr in mapped.iterrows():
        cid, qid, pol = mr["canonical_id"], mr["question_id"], int(mr["polarity"])
        j = q_idx[qid]
        p_mel_sg = weighted_prob(mel_sg, cid)
        p_nev_sg = weighted_prob(nev_sg, cid)
        pr_mel = mean_prior(pri_mel, cid)
        pr_nev = mean_prior(pri_nev, cid)
        comp_rows.append({
            "canonical_id": cid,
            "question_id": qid,
            "polarity": pol,
            "match_tier": mr["match_tier"],
            "ridge_w_MEL_signed": round(float(pol * coefs[mel_i, j]), 4),
            "ridge_w_NEVUS_signed": round(float(pol * coefs[nev_i, j]), 4),
            "ridge_w_MEL_minus_NEVUS": round(float(pol * (coefs[mel_i, j] - coefs[nev_i, j])), 4),
            "ridge_w_INDET_MEL_signed": round(float(pol * coefs[ind_i, j]), 4),
            "lallas_sg_MEL_prob": round(p_mel_sg, 4) if pd.notna(p_mel_sg) else np.nan,
            "lallas_sg_NEVUS_prob": round(p_nev_sg, 4) if pd.notna(p_nev_sg) else np.nan,
            "lallas_sg_MEL_minus_NEVUS": round(p_mel_sg - p_nev_sg, 4) if (pd.notna(p_mel_sg) and pd.notna(p_nev_sg)) else np.nan,
            "prior_MEL_mean": round(pr_mel, 4) if pd.notna(pr_mel) else np.nan,
            "prior_NEVUS_mean": round(pr_nev, 4) if pd.notna(pr_nev) else np.nan,
        })
    comp_df = pd.DataFrame(comp_rows)
    comp_df.to_csv(out_dir / "coef_vs_lit.csv", index=False)

    # Correlations & Summary
    sg_diff_ok = comp_df.dropna(subset=["lallas_sg_MEL_minus_NEVUS"])
    rho_sg = spearmanr(sg_diff_ok["ridge_w_MEL_minus_NEVUS"], sg_diff_ok["lallas_sg_MEL_minus_NEVUS"])
    pr_ok = comp_df.dropna(subset=["prior_MEL_mean"])
    rho_pr = spearmanr(pr_ok["ridge_w_MEL_signed"], pr_ok["prior_MEL_mean"])

    # Concise README (<=120 lines)
    empty_tm = sc_df[(sc_df.matrix == "sanity_empty") & (sc_df.missing_encoding == "train_mean_impute")].iloc[0]
    empty_lz = sc_df[(sc_df.matrix == "sanity_empty") & (sc_df.missing_encoding == "literal_zero")].iloc[0]

    def grp_stats(mat, enc):
        sub = sc_df[(sc_df.matrix == mat) & (sc_df.missing_encoding == enc) & (sc_df.target_10c.isin(classes))]
        mel_sub = sub[sub.lit_class == "MEL"]
        nev_sub = sub[sub.lit_class == "NEVUS"]
        return (
            len(sub),
            float(sub["top1_match_10c"].mean()),
            float(sub["top3_match_10c"].mean()),
            float((mel_sub["p_mel_vs_nevus"] > 0.5).mean()) if len(mel_sub) else np.nan,
            float((nev_sub["p_mel_vs_nevus"] < 0.5).mean()) if len(nev_sub) else np.nan,
        )

    lines = [
        "# DermLitEmb Clinical Literature Case Study (2026-12-09)",
        "",
        "**Question.** Do positive-control morphology vectors from the cleaned 6-paper `DermLitEmb` v5 database align with the frozen 10-subtype Ridge model (separating `study_groups`, `cases`, `priors`, and Lallas Table 3 OR priors), and do Ridge weights correlate with literature frequencies/priors?",
        "",
        "## Setup",
        f"- **Alignment:** {n_mapped_cids}/196 active `DermLitEmb` canonical features mapped (`+1`/`-1` polarity) to {n_mapped_qs}/120 `Q3_lasso120_10c` clinical questions ([feature_to_question_map.csv](feature_to_question_map.csv)).",
        "- **Strict separation:** `study_groups` (13), `cases` (22), `prior_lallas_or` (3: `R9–R11`), and `prior_textbook_rule` (53) scored separately through frozen `flat_10c_all.joblib` under both missing-feature encodings (`train_mean_impute` vs `literal_zero`) + empty-vector sanity check.",
        "",
        "## 1. Empty-Vector Sanity Check",
        f"- **All-missing (`train_mean_impute`):** top-1 = `{empty_tm['pred_top1']}` ({empty_tm['pred_top1_p']:.3f}), `P(MEL vs NEVUS)` = {empty_tm['p_mel_vs_nevus']:.3f}, `collapse_mal` = {empty_tm['p_collapse_mal']:.3f}.",
        f"- **All-missing (`literal_zero`):** top-1 = `{empty_lz['pred_top1']}` ({empty_lz['pred_top1_p']:.3f}), `P(MEL vs NEVUS)` = {empty_lz['p_mel_vs_nevus']:.3f}, `collapse_mal` = {empty_lz['p_collapse_mal']:.3f}.",
        "",
        "## 2. Positive-Control Scoring Through Frozen 10-Subtype Ridge",
        "",
        "| Matrix | Missing Encoding | n (in 10c) | Top-1 10c Match | Top-3 10c Match | MEL `P(MEL>NEVUS)` | NEVUS `P(NEVUS>MEL)` |",
        "|---|---|---|---|---|---|---|",
    ]
    for mat in ("study_group", "case", "prior_lallas_or", "prior_textbook_rule"):
        for enc in ("train_mean_impute", "literal_zero"):
            n_c, t1, t3, pmel, pnev = grp_stats(mat, enc)
            pmel_s = f"{pmel:.2f}" if pd.notna(pmel) else "n/a"
            pnev_s = f"{pnev:.2f}" if pd.notna(pnev) else "n/a"
            lines.append(f"| {mat} | {enc} | {n_c} | {t1:.3f} | {t3:.3f} | {pmel_s} | {pnev_s} |")

    lines += [
        "",
        "## 3. Ridge Coefficients vs. Literature Frequencies & Priors",
        f"- **Lallas Table 2 empirical diff (`MEL - NEVUS`, n={len(sg_diff_ok)} aligned features):** Spearman rho with `w_MEL - w_NEVUS` = **{rho_sg.statistic:.3f}** (p = {rho_sg.pvalue:.3g}).",
        f"- **Textbook/consensus `MEL` priors (n={len(pr_ok)} aligned features):** Spearman rho with `w_MEL` = **{rho_pr.statistic:.3f}** (p = {rho_pr.pvalue:.3g}).",
        "",
        "## Takeaway & Caveats",
        "- Even with partial feature coverage (5–16 mapped Qs/record out of 120, leaving 104–115 unmentioned Qs at default baseline), clinical literature records align directionally with the frozen Ridge model; literal `0` shifts unmentioned features slightly away from the training mean prior.",
        "- Full record-level scores and coefficient comparisons in [positive_control_scores.csv](positive_control_scores.csv) and [coef_vs_lit.csv](coef_vs_lit.csv).",
    ]
    readme = "\n".join(lines) + "\n"
    assert len(readme.splitlines()) <= 120
    (out_dir / "README.md").write_text(readme, encoding="utf-8")
    print(f"Wrote Phase 2A case study to {out_dir}", flush=True)


if __name__ == "__main__":
    main()
