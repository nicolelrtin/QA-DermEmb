# QA-DermEmb: End-of-Rotation Conference-Readiness Audit

**Target:** ~90% readiness for conference submission (end of rotation wrap-up).  
**Companion map:** [project_narrative/overview_map.html](project_narrative/overview_map.html)  
**Worker-agent handoff:** [AGENT_NEXT_STEPS.md](AGENT_NEXT_STEPS.md)

---

## 1. Must-Fix List (Conference Blockers)

Almost all items below cost **\$0 API** and run locally on GPU/CPU before touching the 1,500 test images.

| # | Item | Why a Reviewer Will Demand It | Cost / Effort |
|---|---|---|---|
| **M1** | **Vision-encoder baselines on ISIC 10k (train → val)** — Run **PanDerm/DermLIP** linear probe (reuse `analysis/dermlip.py`) + **Qwen2.5-VL-7B / SkinGPT-R1** image embeddings (reuse `s12_vlmfeat.py`) with identical patient-grouped Ridge. | Currently ISIC 10k has **zero non-QA vision baselines** (all embedding comparisons sit on Beta 1k). Reviewers will reject without a dermatology vision foundation model baseline on the main dataset. | \$0 · ~1–2 hrs GPU |
| **M2** | **Modality-stratified 10k validation scores** — Split S19 validation metrics by `dermoscopic` (81%) vs `clinical` / `TBP` (19%), plus a dermoscopic-only Ridge ablation. | We already showed clinical photos have ~30% spec vs ~60% dermoscopy (S21). Unstratified headline metrics invite immediate confounding critiques. | \$0 · ~30 min |
| **M3** | **Interpretability ablations ("Doubtful No" & Surrounding Skin) on 10k** — (a) Compare Ridge on binary `P(yes) ≥ 0.5` vs continuous `P(yes)` vs `Directional Score`; (b) tag the 120 Qs into lesion-intrinsic vs surrounding-skin/context and run lesion-only Ridge. | Central claim is clinician-readable interpretability, yet ~70% of Qs are affirmed <5% of the time and half of top drivers act via hesitant "no"s or background skin. Quantify how much signal is explicit presence vs continuous doubt vs context. | \$0 · ~1 hr |
| **M4** | **Non-linear classifier check on 10k (MLP + GBDT vs Ridge)** — Fit MLP & GBDT on 7,000 × 120 Sonnet train answers (patient-grouped CV) and score on val. | Ridge tied MLP at n=1,000, not n=7,000. Reviewers will ask whether linear interpretability sacrifices accuracy at scale. | \$0 · ~30 min |
| **M5** | **Run Blind Stanford DDI locally (S22)** — Nicole downloads DDI into `/home/ntin/restricted/ddi/raw/`, runs `reports/2026-12-07_ddi_blind/run.sh`, and reviews `disease_to_subtype.csv` with the dermatologist. | ISIC has 0 malignant Fitzpatrick VI images. DDI is the only available test of missed cancers (sensitivity) on dark skin. | \$0 · ~70 min GPU |
| **M6** | **Formalize 10-subtype error anatomy & OVR-AUROC vs Bal-Acc explanation** — Port S11's lineage vs malignancy-group error breakdown to 10k val and record the Dec 7 threshold-shift check (≤2 pt gain). | Explains why 0.548 top-1 bal acc / 83.9% top-3 with 0.896 mean OVR AUROC reflects look-alike competition, not broken calibration. | \$0 · ~30 min |
| **M7** | **Final one-shot Held-Out Test evaluation (1,500 images)** — Execute **last**, after M1–M6 and executive decisions lock. Score all final models & baselines once (reporting all 1,500 and 1,122 patient-disjoint). | Unseen test performance is mandatory for submission. Budget headroom is ample (~\$47.50 of ~\$448 remaining post-Dec 1). | ~\$47.50 + GPU |

---

## 2. Optional-Fix List (High Value, Non-Blocking)

| # | Item | Value Added | Cost / Effort |
|---|---|---|---|
| **O1** | **Hybrid fusion (QA-Emb + PanDerm embeddings)** on 10k train → val | Tests whether combining readable answers + vision features crosses the **0.90 clinical AUROC target** (strong paper result). | \$0 · ~20 min |
| **O2** | **Concept Bottleneck baseline (DermLIP statement-scoring on the 120 Qs)** | Directly fills Plan E(c) (non-generative interpretable baseline) using `analysis/dermlip.py` already in repo—much cleaner than searching for a Fisher-info model. | \$0 · ~30 min |
| **O3** | **Fix SkinGPT-R1 reasoning speed (1 tok/s bug) OR drop zero-shot row** | Current no-reasoning zero-shot (0.60 / 0.24) is an admitted strawman. Either fix generation speed for a fair 100-image check or remove it from paper tables. | \$0 · ~1–2 hrs |
| **O4** | **Audit SkinGPT-R1 anomalies** | Explain why SkinGPT-R1 dropped on the 396 shared-patient val images (`0.485 → 0.458`) and count answers where Yes+No token mass < 0.90. | \$0 · ~20 min |
| **O5** | **Sonnet negation check (10 imgs) & Opus agreement (50 imgs)** | Current negation consistency figure uses Opus on n=2 while the paper uses Sonnet. Nice rigor upgrade if budget allows. | ~\$2.40 / ~\$22 |
| **O6** | **Lightweight literature / clinician positive-control check** | Instead of waiting on 607-paper scraping (`revamp_tmp`), score 10 canonical dermatologist-verified subtype profiles through frozen Ridge. | \$0 · derm input |
| **O7** | **Repo hygiene** | Fix stale lines in `FINDINGS.md` (line 7) and `PROJECT.md` (budget mismatch in Open Qs); drop unused `Coherence_Score` (r=0.98 with Directional). | \$0 · ~15 min |

---

## 3. Candid Critique of the Original Agent

### What It Did Well
- **Experimental hygiene:** Content-addressed caching, synthetic null/planted checks (S6), patient + perceptual-hash duplicate grouping (`groups.py`), frozen training cutoffs (S14/S19), permutation checks, spend ledger guardrails, and blind local DDI isolation (S22).

### Where It Fell Short
1. **Severe verbosity & documentation bloat:** `PROJECT.md` (48 KB), `FINDINGS.md` (50 KB), `experiments_log.md` (49 KB), and 25+ long READMEs repeat the same glossaries and caveats. Files grew too long to keep synchronized (e.g., `FINDINGS.md` line 7 still claims results are from 1–10 images; `PROJECT.md` Open Questions still lists \$18.42 spent instead of \$52.11).
2. **HTML/template sprawl over scientific baselines:** Built 4 separate 1.5–10 MB standalone HTML pages across diverging templates (`explore.html`, `narrative.html`, `train_narrative.html`, `val_narrative.html`) and ran 4 cosmetic revisions of the skin-tone tab—while leaving **all vision-embedding baselines (PanDerm, SkinGPT, Qwen), modality splits, and non-linear classifiers completely unrun on the actual 10k dataset**.
3. **Violated its own "smallest test first" rule on `Q4_skintone8`:** Paid **\$33.69** to run 8 skin-tone questions on all 8,500 train+val images before testing on just the **766 images with recorded Fitzpatrick labels** (which would have cost **\$3.00** and immediately revealed ρ = 0.13 and modality confounding).
4. **Left central interpretability tension untested:** Repeatedly noted the "doubtful no" phenomenon (309/446 Qs affirmed <5% of the time; top false-alarm drivers affirmed on 0–1%) without running the 10-minute binary vs continuous ablation needed to quantify it.
5. **Kept two models when one is strictly better:** Kept a separate 2-class Reference Ridge (0.879 AUROC) alongside the 10-subtype Ridge even though summing the 10-subtype probabilities beats it on *both* Beta 1k (0.843 vs 0.837) and 10k val (**0.887** vs 0.879), and calibrated thresholds + Case Study 1 only on the weaker model.
6. **Silent workflow gaps:** Never documented why MILK10k was dropped for ISIC 10k on Nov 22; wrote the 10k answering report retroactively; didn't confirm patient grouping on the 10k Lasso run; relies on hardcoded stage hashes across scripts.

---

## 4. High-Level Executive Decisions Needed from Nicole

Please decide these 6 calls before the worker agent executes the final sprint and touches the test set:

1. **Single unified model vs two models?**  
   *Options:* (A, **Recommended**) Unify paper on the single **10-subtype Ridge** (read directly for 10 subtypes, summed for benign vs malignant at **0.887 AUROC**, and normalized for naevus vs melanoma at **0.926**), freezing its 95%-sensitivity cutoff on training CV; or (B) keep separate 10-subtype + 2-class models.
2. **Is the 0.90 AUROC target a hard gate before touching the 1,500 test split?**  
   *Options:* (A, **Recommended**) Freeze current 120-Q model after M1–M6 (and optionally O1 hybrid fusion) and run the 1,500 test set for end-of-rotation wrap-up; or (B) hold test set until new literature questions are added.
3. **Literature branch (Plan F) scope for this submission?**  
   *Options:* (A, **Recommended**) Spin `projects/revamp_tmp` out as a post-rotation workstream, and use a lightweight 10-subtype dermatologist/textbook positive-control check for this paper; or (B) drop Plan F entirely from v1; or (C) pause submission to scale `revamp_tmp`.
4. **External evaluation scope?**  
   *Options:* (A, **Recommended**) ISIC 10k Test (1,500) + Blind DDI (local VLMs) is sufficient for conference submission; or (B) email Stanford for Sonnet API permission on DDI / revive MILK10k.
5. **Non-QA interpretable baseline (Plan E(c))?**  
   *Options:* (A, **Recommended**) Use **DermLIP cosine-similarity scoring on the 120 questions** (zero-cost CLIP Concept Bottleneck baseline); or (B) pursue a Fisher-information model.
6. **SkinGPT-R1 zero-shot diagnosis?**  
   *Options:* (A, **Recommended**) Drop the unfair no-reasoning zero-shot row from main tables unless a 1-hour speed fix succeeds for a fair 100-image reasoning check; or (B) keep it explicitly footnoted as a lower bound.
