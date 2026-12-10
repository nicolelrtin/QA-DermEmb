# v4 Audit & Concrete v5 Fix List (All 5 Beta Papers)

All five `v4` annotation sets were audited directly against their source PDFs (including the user-supplied Pusiol PDF). Below are the exact row-level fixes, the automated disposition of the 40 prior `for_nicole.md` questions, and the 6 remaining judgment calls for Nicole.

---

## 1. Paper-by-Paper Fix Tables (`v4` → `v5`)

### A. `pusiol2015_meltump_case_series` *(renamed from `pusiol2016_meltump_case_series`; published in Acta Dermatovenerol Croat 2015;23(3):185-194)*
**Root cause of errors:** `pdftotext` scrambled Table 1 (pp. 189–192), dropping 2 body sites, 4 lesion sizes, and Case 7's entire dermoscopy entry.

| Target | v4 State | Required v5 Fix |
|---|---|---|
| `R4` (case 3) | `body_site` empty | Set `body_site = Trunk` (verified Table 1, p. 189). |
| `R5` (case 4) | `body_site` empty; size dropped | Set `body_site = Back`; **add note** `sized 6x5 mm` (`present, stated, naked_eye`, quote from Table 1). |
| `R6` (case 7) | All dermoscopy dropped | **Add dermoscopy notes** from Table 1 (p. 190): `"A lesion devoid of evident pigmentation, vascular pattern with irregular vessels (glomerular, linear and hairpin) throughout the lesion."` → absent pigmentation (`absent, stated, dermoscopy`) + irregular / glomerular / linear / hairpin vascular pattern (`present, stated, dermoscopy`). |
| `R7` (case 12) | Size dropped | **Add note** `sized 9x6 mm` (`present, stated, naked_eye`, Table 1 p. 191). |
| `R8` (case 13) | Size dropped; `N49` deleted | **Add note** `sized 6x4 mm` (`present, stated, naked_eye`, Table 1 p. 191). **Restore `N49`** (`hypercromic`, matches Fig 6A photo & `"Compound pigmented"` histology) and note Table 1's `"hypochromic"` contradiction in `reader_comment`. |
| `R9` (case 14) | Size dropped | **Add note** `sized 6x4 mm` (`present, stated, naked_eye`, Table 1 p. 192). |
| `N11–N70` (fig A) | `how_seen = naked_eye` | Change macroscopy **figure-legend** notes to `clinical_imaging` (keep Table 1 prose/size notes as `naked_eye`). |
| `R13` (`N80–N86`) | `diagnostic_rule` (Argenziano 7-point checklist), all `present, stated` | **Keep criteria, fix record type:** Paper gives no scores/threshold, so all-`present` `diagnostic_rule` is invalid. Convert/merge into `melanoma` `typical_presentation` with `occurrence = optional`, `firmness = stated`, and note `"From cited Argenziano 7-point checklist; scoring/threshold not stated in paper"` in `reader_comment`. |
| `N5` (deleted) | Deleted by reviewer | **Keep deleted.** Results text (`"3 lesions > 6 mm"`, `"median 9.25 mm"`) contradicts Table 1 (5/8 lesions are >6 mm; 9.25 is the mean, median is 8.5 mm). |
| `N1`, `N64`, `N77` | Kept in v4 | **Keep as-is** under v5 defaults (`N1` cohort summary stat; `N64` `"reminiscent of..."` = `stated`; `N77` histological correlate = `mechanistic`). |
| `R11` (deleted) | AFIP MELTUMP definition deleted | **Restore** as `typical_presentation` (`bulky`, `exophytic` as `present, hedged, naked_eye`; `dermal` as `depth_location`). |

### B. `garbe2025_melanoma_guideline`
**Root cause of errors:** Reviewer rubber-stamped `148/148` rows as `keep` despite flagging 12 items as uncertain; narrative prose mislabeled as `consensus`.

| Target | v4 State | Required v5 Fix |
|---|---|---|
| 85 `consensus` notes | `evidence_type = consensus` | Change all **non-voted** guideline narrative notes (Sections 2, 7.1, 7.3) to `observational`. PDF confirms EADO/EDF/EORTC voting applies only to boxed Recommendations 1–10 (none describe lesion appearance). Keep `mechanistic` on `N56, N60, N61`. |
| `R11` (EFG rule) | `diagnostic_rule` under `"potentially aggressive melanoma"`, all `present` | **Keep criteria, fix record type:** Paper states no combining logic (and introduces EFG specifically for `Nodular melanoma (NM)`). Move `Elevated`, `Firm`, `Growing` into `Nodular melanoma (NM)` (`R10`) as `typical_presentation` with `occurrence = optional`, `firmness = stated` (and note `"From cited EFG rule; combining logic not stated in paper"` in `reader_comment`). |
| `R1` (`N1`, `N2`) | `heavily pigmented` & `amelanotic` both `optional` | Add `alternative_group = pigmentation` (mutually exclusive). Deduplicate overlap with `N11` (`hypo- or amelanotic`). |
| `R3` & `R4` | Split `Amelanotic melanoma` vs `Amelanotic/hypomelanotic melanoma`; `N40`/`N41` duplicate `"no or little pigment"` | **Merge** `R3`+`R4` into `Amelanotic/hypomelanotic melanoma` and deduplicate `N40`/`N41` into one note (`dermoscopy`, noting macroscopic in `reader_comment`). |
| `N3–N6`, `N80` | `firmness = stated` (`"Typical macroscopic..."`, `"primarily nodular"`) | Change to `firmness = hedged` under v5 hedge default (`"characteristic"` stays `stated`). |
| `N102` (`R13`, Fig 2B) | `feature_as_written = pigment network` | Change to `atypical pigment network` (`"atypical globules and pigment network"` distributes `"atypical"`). |
| `N118` (`R15`, Fig 3A) | Quote `"characteristic pattern ridge pattern"` | Keep verbatim (verified publisher typo in PDF p. 8 for `"parallel ridge pattern"`); note typo in `reader_comment`. |
| `N22–N23`, `N52–N53`, `N76–N79`, `N84–N85`, `N124–N125` | Verified against PDF | **Keep as-is** (consistent with Nicole's scope rulings and Fig 3 legends). |

### C. `menzies1996_featureless_melanoma`
**Root cause of errors:** Reviewer kept `99/100`; `N85` broke `expand_vectors.py`; data-derived model mislabeled `consensus`.

| Target | v4 State | Required v5 Fix |
|---|---|---|
| `N85` (`R13`) | `percent = "50%"`, `firmness = hedged` | Change to `percent = 50` (bare number) and `firmness = stated` (quantitative override). |
| `R1` (`N1–N11`) | `evidence_type = consensus` | Change to `observational` (Table 2 is the authors' own data-derived model from their 62-melanoma training set, not a consensus panel). |
| `N16` (`R3`) | `absent`, empty `k`/`n` | Set `k = 0`, `n = 6` (matches `N14`, `N15` in the same 6-lesion group). |
| `R5–R10` (`N22, N32, N36, N47, N59, N70`), `N33`, `N48`, `N86`, resolved 9-criteria notes | Verified against PDF | **Keep as-is** under v5 defaults (shared Fig 1/2 titles valid; `"true pseudopods arising from a network"` unsplit; `"41% lacked"` and Table 2 footnote properly omitted). |

### D. `fried2021_dermoscopy_delphi` *(re-read cleanly in v5)*
Visually verified against JAMA PDF pp. 192–194: `N23–N24` belong under `R6` (SCC); `N86` (`Atypical fibrillar pattern`, 88%/96%) belongs under `R23` (ALM); `N113–N115` (88%/100%/84%) are verified footnote typos; `Lichen planuswlike` (`R10`) is a literal JAMA publisher typo (not OCR damage); `Dermoscopic features of the face` is a site heading (rightly omitted).

| Target | v4 State | Required v5 Fix |
|---|---|---|
| `R16` (benign nevi, 10 rows) | `optional`, no group (`1,024` combos) | Add `alternative_group = global_pattern` (`10` combos). |
| `R26` (acral nevi, 5 rows) | `optional`, no group (`32` combos) | Add `alternative_group = global_pattern` (`5` combos). |
| `R20` (Spitz nevi) | All `present`; stale `"required"` comment | Set `Vascular pattern` and `Starburst pattern` to `optional` + `alternative_group = global_pattern`; keep `Negative network` & `White shiny lines` independent. Clean stale comment. |
| `N18` & `R10` comments | Stale `"required"` wording / wrong OCR note | Remove stale `"required"` text; note `planuswlike` as a publisher typo. |
| `class` column (`R2–R5, R8–R10, R14–R15, R20, R30`) | Guessed / `OTHER` | Re-assign deterministically once canonical 10-class `class_map.csv` is loaded (§3 #6). |

### E. `mahmood2026_perineuriomatous_nevus` *(re-read cleanly in v5)*
Cleanest paper; verified accurate against PDF pp. 2–8 (`R1` case, `R2` Table 1 summary, `R3` dermatofibroma differential).

| Target | v4 State | Required v5 Fix |
|---|---|---|
| `R2` `body_site` | Full prose frequency sentence (`"More commonly on sites..."`) | Clear `body_site` (move prose to `reader_comment`) or record clean site values only. |
| All rows | Script-patched from v3 | Run clean v5 reader + QA pass to confirm `clinical_imaging` on Figure 1a clinical photo vs `naked_eye` on prose, and confirm zero stale v3 comments. |

---

## 2. Disposition of the 40 Prior `for_nicole.md` Questions

Of the **40** questions escalated in v4 (`garbe2025`: 18, `menzies1996`: 11, `pusiol2016`: 11):
- **34 items are auto-resolved** by the v5 Default Policy Table (`how_seen`, `evidence_type`, hedge list, quantitative override, `alternative_group`, shared figure titles, exact typo quoting, cohort summary stats, unsplit compound phrases, non-inverted negative percentages, histological correlates as `mechanistic`).
- **6 genuine judgment calls remain** for Nicole's quick sign-off (below).

---

## 3. Finalized Decisions from Nicole (Locked In)

All 6 judgment calls are resolved — execute directly:

1. **Pusiol `R11` (AFIP MELTUMP definition):** **Restore** as `typical_presentation` (`present, hedged`, `naked_eye` + `dermal` as `depth_location`).
2. **Pusiol `R8` / Case 13 contradiction (`Fig 6A` `"hypercromic"` vs `Table 1` `"hypochromic"`):** **Keep `N49` (`hypercromic`)** and log the Table 1 contradiction in `reader_comment`.
3. **Garbe `R3` vs `R4`:** **Merge** into one record (`Amelanotic/hypomelanotic melanoma`), deduplicating `N40`/`N41`.
4. **Cited checklists without scoring/threshold logic (Garbe `R11` EFG rule; Pusiol `R13` 7-point checklist):** **Keep** — never omit. Record as `typical_presentation` under the target diagnosis (`Nodular melanoma (NM)` for EFG; `melanoma` for 7-point checklist) with `occurrence = optional`, `firmness = stated` (unless the paper explicitly states all items are required) and note the checklist name in `reader_comment`.
5. **Garbe `N102` (Fig 2B):** Record as **`atypical pigment network`**.
6. **Admin / taxonomy:** (a) Rename `pusiol2016_meltump_case_series` → `pusiol2015_meltump_case_series` everywhere; (b) Populate `skill/lesion-record-annotation/class_map.csv` from Nicole's uploaded 10-class list.
