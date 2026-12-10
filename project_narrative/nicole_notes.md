# Nicole's Presentation & Q&A Notes

Quick-reference crib sheet for presentation talking points and anticipated reviewer questions (paired with `project_narrative/`).

---

## 1. What is the unified cutoff `t = 0.2309`?

- **What it is:** A **probability cutoff** on the collapsed benign-vs-malignant screening score $p_{\text{mal}} \in [0, 1]$ computed from the 10-subtype Ridge model (`collapse_malignant` in `qaemb/stages/s11_subtypes.py`).
- **How $p_{\text{mal}}$ is formed:** Averages the malignant subtype probabilities (3 classes) against the benign subtype probabilities (5 classes), ignoring the 2 indeterminate classes so equal prior odds stays at `0.5`:
  $$p_{\text{mal}} = \frac{\frac{1}{3}\sum_{c \in \text{malignant}} P_c}{\frac{1}{3}\sum_{c \in \text{malignant}} P_c + \frac{1}{5}\sum_{c \in \text{benign}} P_c}$$
- **How `t = 0.2309` was chosen:** Frozen on the **7,000 training images** (5×5 grouped CV OOF; per-repeat range `0.2253–0.2431`) as the highest threshold catching **95% of malignant lesions** (`reports/2026-12-09_isic10k_modality_and_errors/unified_cutoff.json`).
- **Validation performance (1,500 val):** Flagging $p_{\text{mal}} \ge 0.2309$ gives **0.943 Sens / 0.596 Spec** (`0.940 Sens / 0.575 Spec` on the 1,104 unshared-patient val images).
- **Important distinction:** `t = 0.2309` governs **only** the binary screening operating point; it does **not** affect `10c Bal Acc = 0.548`, which uses 10-way `argmax`.

---

## 2. Why is AUROC (`0.887` / `0.896`) much higher than Bal Acc (`0.548`)?

1. **Different tasks and baselines:**
   - `Summed Mal AUROC = 0.887` is a **2-class** (benign vs malignant) ranking metric (chance = `0.50`). Even at `t = 0.2309`, binary balanced accuracy is $(0.943 + 0.596) / 2 = \mathbf{0.770}$.
   - `10c Bal Acc = 0.548` is **10-class winner-take-all top-1** recall across all subtypes (chance = `0.10`).
2. **OVR AUROC (`0.896`) vs 10-way `argmax` (`0.548`):**
   - One-vs-rest AUROC only asks whether the true subtype beats the **average** of the other 9 (most of which come from unrelated lineages). `argmax` must beat **every** close clinical look-alike simultaneously.
3. **Proof from error anatomy (`685` errors on 1,500 val; `error_anatomy_summary.csv` & `error_anatomy.csv`):**
   - **Top-1 `0.543` → Top-2 `0.731` → Top-3 `0.839`** (the right subtype is usually 2nd or 3rd).
   - **74.0% of errors stay within the same lineage** — e.g., `indeterminate melanocytic` has `0.919` OVR AUROC but `0.418` recall because `25.4%` lose to `flat melanotic pigmentation`; `malignant adnexal follicular` and `malignant epidermal` swap `12.8–15.0%`; `indeterminate epidermal` loses `15.9%` to `malignant epidermal`.
4. **Genuine fine-grained overlap, not a calibration/threshold bug:**
   - Per-class probability multipliers score `0.543` (`Δ = -0.005`) when train-fitted and at most `0.573` (`+0.025`) with a val oracle (`threshold_shift.csv`).
   - Fine-grained image features directly close part of the gap: **PanDerm 512-D** reaches `0.678` Bal Acc (`0.930` AUROC), and **Hybrid Sonnet 120-Q + PanDerm** reaches `0.685` Bal Acc (`0.935` AUROC).

---

## 3. Quick-Response Talking Points

- ***"Why is the malignant cutoff `0.23` instead of `0.50`?"*** → *"Clinical screening targets 95% cancer sensitivity (`t = 0.2309` frozen on 7k train CV), which naturally lowers the probability bar below 0.5 while still clearing ~60% of benign lesions."*
- ***"Why is 10-class Bal Acc ~0.55 when AUROC is ~0.89?"*** → *"AUROC `0.887` is benign-vs-malignant ranking (binary balanced accuracy at the 95% cutoff is `0.770`), and `0.896` OVR AUROC compares each subtype against 9 mostly unrelated ones. Top-1 `argmax` drops because 74% of errors are near-neighbor confusions within the same lineage — Top-3 accuracy is already `0.839`, and threshold tuning adds ≤2.5 pts even in an oracle check."*
