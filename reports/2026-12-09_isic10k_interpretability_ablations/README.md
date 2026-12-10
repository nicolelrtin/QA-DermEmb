# ISIC 10k Interpretability Ablations (2026-12-09)

**Question.** How much of Sonnet 120-Q's 10-subtype accuracy comes from explicit affirmative detections (`P(yes) >= 0.5`) vs continuous graded doubt among 'no' answers (`Directional Score`, `P(yes)`) vs lesion-intrinsic vs surrounding-skin cues?

## Setup
- **Doubtful-No ablation:** Identical patient-grouped 10-subtype Ridge on 7,000 train -> 1,500 val (and 1,104 unshared), 1,000 patient-bootstrap CIs.
- **Lesion vs context tags:** Exported 120 draft tags (`lesion_intrinsic`: 82, `surrounding_skin_or_context`: 36, `photo_artefact`: 2) to [q3_120_lesion_context_draft_tags.csv](q3_120_lesion_context_draft_tags.csv). **Paused before running lesion-only vs context-only Ridge pending Nicole's 5-min tag review.**

## Results — 'Doubtful No' Ablation (1,500 Val)

| Feature Encoding | 10c Bal Acc (95% CI) | Macro-F1 | Summed Mal AUROC (95% CI) | Spec @ 95%Cut | Δ Bal Acc vs Dir | Δ AUROC vs Dir |
|---|---|---|---|---|---|---|
| Directional Score (reference) | 0.548 (0.511–0.581) | 0.501 | 0.887 (0.867–0.904) | 0.594 | reference | reference |
| Continuous P(yes) | 0.541 (0.506–0.576) | 0.496 | 0.882 (0.862–0.901) | 0.581 | -0.008 (-0.027, +0.013) | -0.005 (-0.010, +0.002) |
| Binary P(yes) >= 0.5 | 0.487 (0.454–0.523) | 0.440 | 0.845 (0.819–0.868) | 0.436 | -0.062 (-0.096, -0.026) | -0.042 (-0.057, -0.027) |
| Positive-only max(0, Directional Score) | 0.473 (0.439–0.504) | 0.436 | 0.854 (0.832–0.875) | 0.455 | -0.075 (-0.106, -0.045) | -0.033 (-0.048, -0.018) |

## Results — 1,104 Patient-Disjoint Val

| Feature Encoding | 10c Bal Acc (95% CI) | Summed Mal AUROC (95% CI) | Δ Bal Acc vs Dir |
|---|---|---|---|
| Directional Score (reference) | 0.535 (0.495–0.572) | 0.882 (0.859–0.903) | reference |
| Continuous P(yes) | 0.525 (0.487–0.563) | 0.875 (0.850–0.898) | -0.010 (-0.033, +0.015) |
| Binary P(yes) >= 0.5 | 0.483 (0.445–0.521) | 0.840 (0.813–0.867) | -0.053 (-0.093, -0.010) |
| Positive-only max(0, Directional Score) | 0.464 (0.425–0.501) | 0.839 (0.811–0.866) | -0.072 (-0.107, -0.038) |

## Next Step
- Once Nicole reviews `q3_120_lesion_context_draft_tags.csv`, run `python reports/2026-12-09_isic10k_interpretability_ablations/run_interpretability.py --run-context-ablation`.
