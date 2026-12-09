# Orchestrator Handoff: QA-DermEmb Conference Wrap-Up & DermLitEmb

Execute Phases 0–3 in order on the remote workstation. **Do NOT touch the 1,500 ISIC 10k test images until Nicole explicitly approves Phase 4.**

---

## Locked Executive Decisions (Do Not Re-Ask)

1. **Unified single model:** Lead and report solely from the **10-subtype Ridge model** (0.548 bal acc; 0.887 summed malignancy AUROC; 0.926 naevus–melanoma AUROC). Freeze its 95%-sensitivity cutoff on 7k training CV (`collapse_malignant`) and retire the separate 2-class Reference Ridge from primary results.
2. **AUROC > 0.90 is a target, not a hard gate:** Freeze after Phases 1–3 (plus optional hybrid QA+PanDerm fusion check) and proceed to Phase 4 when approved.
3. **Clinical literature branch stays active:** Graduate `projects/revamp_tmp/` → `projects/DermLitEmb/` and execute the literature case study in parallel.
4. **External evaluation scope:** ISIC 10k Test (1,500) + local Blind DDI (656, Nicole-triggered). No MILK10k; no Stanford API exception request.
5. **SkinGPT-R1 zero-shot:** Time-box debugging the ~1 tok/s reasoning slowdown to 1–2 hrs; if unfixed, drop the unfair no-reasoning zero-shot row from main paper tables.
6. **Plan E(c) interpretable baseline:** Use zero-cost **DermLIP 120-Q statement cosine scoring** + Ridge (Concept Bottleneck baseline) alongside the PanDerm vision probe.

---

## Operating Rules (Mandatory)

1. **Concise reports only (≤120 lines per README):** Question → Setup → Results Table → Takeaway/Caveats. Never repeat the full experiment glossary or boilerplate caveats.
2. **Smallest test first:** Never launch a paid API batch >100 images before validating on a small labelled pilot.
3. **No monolithic HTML rebuilds:** Output clean CSVs + concise markdown in `reports/<date>_<name>/`. Only update `project_narrative/index.html` once all final tables lock.
4. **Zero leakage:** Keep scaling, λ tuning, and cutoffs inside `D3_isic10k_train` (patient-grouped 5×5 CV via `qaemb/models/groups.py`). Score `D4 + D4b` (1,500 val) once per ablation/baseline; never read the test split before Phase 4.
5. **Programmatic checks:** Assert 0 missing rows, 0 lesion overlap, and identical patient groups across compared models.

---

## Phase 0: Graduate `projects/revamp_tmp/` → `projects/DermLitEmb/` (Run First)

Stabilize paths before starting downstream scripts (`projects/revamp_tmp/SUBPROJECT_HANDOFF.md` §4):

1. Salvage assets from `projects/qa-dermemb-lit/` (`data/`, paper lists, consensus/class files) into `revamp_tmp/salvaged_from_qa_dermemb_lit/`.
2. Rename `mv projects/revamp_tmp projects/DermLitEmb`.
3. Verify inside `projects/DermLitEmb/`:
   - `python3 build_vectors.py --version v5`
   - `python3 build_database.py --version v5`
   - `python3 -m unittest tests/test_database.py -v`
4. Archive and remove old `projects/qa-dermemb-lit/` (`tar -czf qa-dermemb-lit_archive_2026-12-09.tar.gz qa-dermemb-lit && rm -rf qa-dermemb-lit`).

---

## Phase 1: ISIC 10k Conference-Readiness Sprint (\$0 API, Local GPU/CPU)

### Step 1 — Vision Baselines & Hybrid Fusion (`reports/<date>_isic10k_vision_baselines/README.md`)
1. **PanDerm / DermLIP linear probe (`D3_isic10k_train` → `D4 + D4b`):**
   - Reuse `analysis/dermlip.py` (`redlessone/DermLIP_PanDerm-base-w-PubMed-256`) to extract L2-normalized image embeddings for 7,000 train + 1,500 val (cache `.npz` under `outputs/qaemb/`).
   - Fit patient-grouped 10-subtype Ridge (21-value λ grid, inner log-loss CV, frozen 95%-sens `collapse_malignant` cutoff) and score on all 1,500 val and 1,104 patient-disjoint val (1,000 patient-bootstrap CIs).
2. **DermLIP 120-Q Concept Bottleneck (Plan E(c)):**
   - Score the 120 questions via `encode_texts` image–text cosine similarity, fit patient-grouped 10-subtype Ridge on train, score on val.
3. **Qwen2.5-VL-7B & SkinGPT-R1 image embeddings (`s12_vlmfeat.py`):**
   - Extract `img_L0` and `img_L28` on 7k train + 1.5k val (add a flag to skip the slow dual-order diagnosis pass unless needed) and fit/score identical Ridge models.
   - *Taxonomy alignment check:* `conf/base.yaml` (`vlmfeat.candidates`) currently maps `Solar lentigo` → `flat melanotic pigmentation`, whereas `DermLitEmb`'s verified ISIC-DX `class_map.csv` maps `solar lentigo` → `OTHER` (benign epidermal proliferation) and `lentigo NOS` / `ink-spot lentigo` → `FLAT_PIG`. Align `conf/base.yaml` before any candidate-label readout.
4. **Hybrid fusion check:** Concatenate standardized Sonnet 120-Q Directional Scores + PanDerm image embeddings, fit 10-subtype Ridge on train, score on val—check whether summed malignancy AUROC crosses **0.90**.

### Step 2 — Unified Cutoff, Modality Split & Error Anatomy (`reports/<date>_isic10k_modality_and_errors/README.md`)
1. Freeze the training-CV 95%-sensitivity cutoff for the unified 10-subtype `collapse_malignant` score and report validation sensitivity/specificity.
2. Join S19 `predictions.parquet` with ISIC `image_type` and report 10-subtype bal acc, macro-F1, summed malignancy AUROC, and sens/spec split by `dermoscopic` (~81%) vs `clinical` / `TBP` (~19%) (suppress metrics where n < 20). Run a **dermoscopic-only training ablation** evaluated on dermoscopic validation images.
3. Port S11's **10-subtype error anatomy** to 10k val (% errors within right melanocytic/non-melanocytic lineage, % within right malignancy group, top-1/2/3 accuracy) and formalize the Dec 7 per-class threshold-shifting check (confirming ≤2 pt gain, explaining 0.548 bal acc vs 0.896 mean OVR AUROC).

### Step 3 — Interpretability Ablations (`reports/<date>_isic10k_interpretability_ablations/README.md`)
1. **"Doubtful No" ablation (10k train → val):** Compare 10-subtype Ridge on (a) `Directional Score`, (b) continuous `P(yes)`, (c) binary `P(yes) ≥ 0.5`, and (d) positive-only `max(0, Directional Score)`.
2. **Lesion-only vs. Surrounding-skin ablation:** Export the 120 questions in `Q3_lasso120_10c` with draft tags (`lesion_intrinsic` vs `surrounding_skin_or_context` vs `photo_artefact`) for a 5-min Nicole sanity check, then fit/score lesion-only vs context-only Ridge.

### Step 4 — Non-Linear Ceiling & SkinGPT-R1 Diagnostics (`reports/<date>_isic10k_classifiers_and_checks/README.md`)
1. Fit **MLP, HistGradientBoosting, RF, Elastic Net, Lasso** on 7k × 120 Sonnet train answers using strict `groups.py` patient grouping, then score on 1,500 val.
2. Diagnose why SkinGPT-R1 dropped on the 396 shared-patient val images (`0.485 → 0.458`) and log exact count/share of answers with Yes+No probability mass < 0.90.
3. Time-box SkinGPT-R1's ~1 tok/s reasoning slowdown (1–2 hrs max). If fixed, score ~100 balanced val images; otherwise remove the unfair no-reasoning zero-shot row from paper tables.

---

## Phase 2: Clinical Literature Case Study (`projects/DermLitEmb/`)

Note: the 6-paper v5.1 DB (`93` records, `1,302` study-group lesions, `22` cases, `58` priors, `196` aligned features) is heavily melanocytic (`MEL`: 45, `NEVUS`: 15, `INDET_MEL`: 11; the other 7 subtypes have 1–4 records each).

1. **Step 2A (Immediate — Melanocytic Case Study on 6-paper v5.1 DB):**
   - Align `DermLitEmb`'s 196 `canonical_id` columns ↔ QA-Emb's 120 questions.
   - Keep `matrix_study_groups_wide.csv`, `matrix_cases_wide.csv`, and `matrix_priors_wide.csv` strictly separate (and evaluate Lallas Table 3 OR priors separately from Table 2 empirical counts per `SUBPROJECT_HANDOFF.md`).
   - Score positive-control vectors through the frozen 10-subtype Ridge using both pre-specified missing-feature encodings (training-mean imputation vs literal 0 + empty-vector sanity check) and compare Ridge coefficients vs literature priors/frequencies.
2. **Step 2B (Scale to All 10 Subtypes via Qwen Harness):**
   - Serve `Qwen2.5-72B-Instruct-AWQ` or `Qwen3-32B` locally (`qwen_harness/README_REMOTE_QWEN.md`), run `qwen_harness/run_qwen_pipeline.py` and `benchmark_qwen.py --gold v5 --candidate qwen_v5`.
   - Enforce go/no-go bar (`100%` mechanical pass, `>= 90%` `k/n` exact match, `>= 80%` canonical feature F1) before prioritizing underrepresented subtypes (`BCC`, `SCC`, `VASC`, `DF`, `INDET_EPI`, `FLAT_PIG`, `INFLAM`) from the salvaged paper list.

---

## Phase 3: Repo Hygiene & Nicole-Triggered Blind DDI

1. **Blind DDI (Nicole runs locally):** Download DDI to `/home/ntin/restricted/ddi/raw/`, run `reports/2026-12-07_ddi_blind/run.sh`, review `disease_mapping_applied.csv` with dermatologist, then inspect aggregate tables in `reports/2026-12-07_ddi_blind/results/`.
2. **Hygiene cleanup:** Fix stale line 7 in `FINDINGS.md`, sync post-Dec 1 spend (`$52.11`, not `$18.42`) in `PROJECT.md`, drop unused `Coherence_Score`, append concise 1-line entries to `FINDINGS.md` and `reports/README.md`, and refresh `project_narrative/overview_map.html`.

---

## Phase 4: Held-Out Test Set (1,500 Images, ~\$47.50) — WAIT FOR NICOLE'S GO-AHEAD

**Do not start until Nicole explicitly confirms all models/baselines are frozen.**

1. Verify `claude.budget` headroom (~$47.50 projected for `Q3_lasso120_10c`, `M_topic`, `I1_claude_max`, 1h cache).
2. Answer the 1,500 test images once with Sonnet (Batch API), Qwen2.5-VL-7B, and SkinGPT-R1; extract PanDerm/VLM embeddings.
3. Score all frozen models once across (a) all 1,500, (b) 1,122 patient-disjoint, and (c) dermoscopic vs clinical splits with 1,000 patient-bootstrap CIs and 200× shuffled-label sanity check. Write final table to `reports/<date>_isic10k_test_final/README.md`.
