---
name: feature-canonicalization
description: Canonicalize raw extracted dermatology feature strings (feature_as_written) into readable, standardized clinical concepts and maintain database/feature_synonyms.json. Use before building cross-paper vector matrices or when adding new annotated papers.
---

# Feature Canonicalization Skill

Goal: map every verbatim `feature_as_written` string from `annotations/<paper>/v5/notes.csv` to one readable dermatological concept in `database/feature_synonyms.json` so downstream vector matrices align features across papers without losing clinical distinctions.

## Naming Principles

- **Readable dermatological language:** Use standard dermoscopic and clinical terms understandable to both dermatologists and ML engineers (e.g., `Atypical pigment network`, `Blue-white veil`, `Hairpin blood vessels`), avoiding cryptic abbreviations (`ABN`) or overly broad buckets (`Pigment anomaly`).
- **One canonical registry:** `database/feature_synonyms.json` stores `categories`, plus `concepts.<canonical_id>` with `display_name`, `category`, `parent_concept` (nullable), `clinical_gloss`, and `raw_features` (exact verbatim strings).
- **100% bijective coverage:** Every unique `feature_as_written` in the corpus must appear in exactly one `raw_features` list. Never drop, split, or mutate raw strings in `canonical_notes.csv`.

## Merge & Anti-Merge Rules

1. **Merge true synonyms:** Collapse capitalization, punctuation, hyphenation (`comedo-like` vs `Comedolike`), UK/US spelling (`color` vs `colour`), publisher typos (`characteristic pattern ridge pattern` -> `Parallel ridge pattern`), and minor lexical variants (`atypical network`, `Atypical pigment network`, `irregular pigment network`).
2. **Never merge opposite or graded qualifiers:** Keep `typical`/`regular`/`uniform` strictly separate from `atypical`/`irregular`, and keep global patterns (`homogeneous` vs `multicomponent` vs `reticular`) strictly separate.
3. **Preserve quantitative & localized subtypes as child concepts:** Sub-features specifying extent, distribution, body-site limitation, or regression type (`regression <10%`, `10-50%`, `>50%`, `blue-gray only`, `white only`, `both types`) remain distinct `canonical_id`s linked via `parent_concept` (e.g., `regression_structures`). Do not merge a parent feature and its quantitative subtype on the same record.
4. **Preserve lesion size numerically and clinically:** Keep verbatim sizes in `canonical_notes.csv`, and group exact measurements into non-overlapping clinical diameter buckets (`< 6 mm`, `6-10 mm`, `> 10 mm`, plus explicit rule thresholds like `> 5 mm` and `cohort summary`).
5. **Preserve negation outside the concept:** Canonicalize the underlying positive morphology (`"dimple sign"` -> `dimple_sign`, `"evident pigmentation"` -> `pigmentation_present`); occurrence (`absent` vs `present`) stays in the matrix value (`0` vs `1`).

## Open-Source Scaling Workflow (Bulk Runs)

When new papers introduce unseen `feature_as_written` strings:

1. **Candidate clustering (SapBERT / BioLORD):** Encode `feature_as_written` + existing `display_name`s with `cambridgeltl/SapBERT-from-PubMedBERT-fulltext` (or `FremyCompany/BioLORD-2023`) and retrieve top-5 nearest `canonical_id` candidates per unseen string (cosine similarity >= 0.78).
2. **LLM Adjudication (Qwen2.5-72B-Instruct / Qwen3-32B):** Ask the model to choose `MERGE <canonical_id>`, `NEW_CHILD <parent_concept>`, or `NEW_CONCEPT` while enforcing rules 1-5 above.
3. **Human/Mechanical Gate:** `build_database.py` validates zero unmapped strings, zero duplicates, valid categories, and **zero conflicting `k`/`n` counts** inside any `study_group` record caused by an accidental merge.
