"""Build the formalized DermLitEmb vector database (database/) from v5 annotations.

Pure Python 3 standard library only.
Reads:
  - annotations/<paper>/v5/records.csv and notes.csv
  - database/feature_synonyms.json

Validates 100% bijective coverage of all verbatim features, resolves same-record
canonical collisions deterministically (failing fast on conflicting study-group counts),
and emits canonical long tables, non-overlapping vector tables, aligned wide matrices,
schema.json, summary.json, and DATABASE_SUMMARY.md.

Run from repo root:
    python3 build_database.py [--version v5]
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from versions import current, papers

HERE = Path(__file__).parent
SYNONYMS_PATH = HERE / "database" / "feature_synonyms.json"
DB_DIR = HERE / "database"

OCC_PRIORITY = {"present": 4, "optional": 3, "counted": 2, "absent": 1}
FIRM_PRIORITY = {"stated": 2, "hedged": 1}
MODALITY_PRIORITY = {"dermoscopy": 5, "clinical_imaging": 4, "naked_eye": 3, "examination": 2, "history": 1}


def load_ontology(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    categories = set(data["categories"])
    concepts = data["concepts"]
    raw_to_cid = {}
    dup_raws = []
    for cid, meta in concepts.items():
        if meta["category"] not in categories:
            raise ValueError(f"Concept '{cid}' has unknown category '{meta['category']}'")
        parent = meta.get("parent_concept")
        if parent is not None and parent not in concepts:
            raise ValueError(f"Concept '{cid}' references unknown parent '{parent}'")
        for raw in meta["raw_features"]:
            if raw in raw_to_cid:
                dup_raws.append((raw, raw_to_cid[raw], cid))
            raw_to_cid[raw] = cid
    if dup_raws:
        raise ValueError(f"Duplicate raw_features in ontology: {dup_raws[:5]}")
    return data, raw_to_cid


def state_code(occ, firmness):
    if occ in ("present", "absent"):
        return f"{occ}:{firmness}"
    return occ


def write_csv(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def build(version="v5"):
    ontology, raw_to_cid = load_ontology(SYNONYMS_PATH)
    concepts = ontology["concepts"]

    canonical_records = []
    canonical_notes = []
    sg_vectors = []
    case_vectors = []
    prior_vectors = []
    collisions = []
    unmapped = defaultdict(list)

    paper_folders = papers()
    seen_papers = []

    for folder in paper_folders:
        base = current(folder, version)
        if not (base / "records.csv").exists() or not (base / "notes.csv").exists():
            continue
        paper_id = folder.name
        seen_papers.append(paper_id)
        with open(base / "records.csv", newline="", encoding="utf-8") as f:
            recs = list(csv.DictReader(f))
        with open(base / "notes.csv", newline="", encoding="utf-8") as f:
            notes = list(csv.DictReader(f))

        rec_map = {r["record_id"]: r for r in recs}
        for r in sorted(recs, key=lambda x: x["record_id"]):
            gid = f"{paper_id}::{r['record_id']}"
            part_of_global = f"{paper_id}::{r['part_of']}" if r["part_of"] else ""
            canonical_records.append({
                "global_record_id": gid,
                "paper_id": paper_id,
                "record_id": r["record_id"],
                "record_kind": r["record_kind"],
                "diagnosis_as_written": r["diagnosis_as_written"],
                "class": r["class"],
                "n_lesions": r["n_lesions"],
                "part_of_global": part_of_global,
                "body_site": r["body_site"],
                "patient": r["patient"],
                "rule_name": r["rule_name"],
                "rule_min_count": r["rule_min_count"],
                "location": r["location"],
            })

        # Map notes and group morphological notes by (record_id, canonical_id)
        morph_by_rec = defaultdict(lambda: defaultdict(list))
        alt_group_notes = defaultdict(list)

        for n in notes:
            raw = n["feature_as_written"].strip()
            cid = raw_to_cid.get(raw)
            if cid is None:
                unmapped[raw].append(f"{paper_id}::{n['note_id']}")
                continue
            meta = concepts[cid]
            gid = f"{paper_id}::{n['record_id']}"
            is_morph = n["how_seen"] != "depth_location"
            canonical_notes.append({
                "global_record_id": gid,
                "note_id": n["note_id"],
                "canonical_id": cid,
                "display_name": meta["display_name"],
                "category": meta["category"],
                "parent_concept": meta["parent_concept"] or "",
                "feature_as_written": raw,
                "occurrence": n["occurrence"],
                "alternative_group": n["alternative_group"],
                "firmness": n["firmness"],
                "k": n["k"],
                "n": n["n"],
                "percent": n["percent"],
                "how_seen": n["how_seen"],
                "is_morphological": "true" if is_morph else "false",
                "basis": n["basis"],
                "evidence_type": n["evidence_type"],
                "agreement": n["agreement"],
                "quote": n["quote"],
                "location": n["location"],
            })
            if is_morph:
                morph_by_rec[n["record_id"]][cid].append(n)
                if n["alternative_group"]:
                    alt_group_notes[(n["record_id"], n["alternative_group"])].append(n)

        if unmapped:
            continue

        # Precompute alternative_group exhaustiveness per (record_id, group)
        alt_stats = {}
        for (rid, grp), gnotes in alt_group_notes.items():
            if all((x["k"] or "").isdigit() and (x["n"] or "").isdigit() for x in gnotes):
                sum_k = sum(int(x["k"]) for x in gnotes)
                n_val = int(gnotes[0]["n"])
                exhaustive = sum_k >= n_val
                residual = round(max(0.0, 1.0 - (sum_k / n_val)), 6) if n_val > 0 else 0.0
                alt_stats[(rid, grp)] = ("true" if exhaustive else "false", f"{residual}")
            else:
                alt_stats[(rid, grp)] = ("", "")

        # Emit vector tables per record
        for r in sorted(recs, key=lambda x: x["record_id"]):
            rid = r["record_id"]
            gid = f"{paper_id}::{rid}"
            kind = r["record_kind"]
            cid_groups = morph_by_rec.get(rid, {})

            for cid in sorted(cid_groups):
                grp = cid_groups[cid]
                meta = concepts[cid]
                note_ids = ";".join(x["note_id"] for x in grp)
                how_seens = ";".join(sorted({x["how_seen"] for x in grp}, key=lambda m: -MODALITY_PRIORITY.get(m, 0)))

                if len(grp) > 1:
                    collisions.append({
                        "global_record_id": gid,
                        "record_kind": kind,
                        "canonical_id": cid,
                        "merged_notes": [{"note_id": x["note_id"], "raw": x["feature_as_written"],
                                          "occurrence": x["occurrence"], "k": x["k"], "n": x["n"],
                                          "percent": x["percent"], "how_seen": x["how_seen"]} for x in grp],
                    })

                if kind == "study_group":
                    probs = []
                    for x in grp:
                        if x["k"].isdigit() and x["n"].isdigit():
                            probs.append(int(x["k"]) / int(x["n"]))
                        elif x["percent"]:
                            probs.append(float(x["percent"]) / 100.0)
                        elif x["occurrence"] == "present":
                            probs.append(1.0)
                        elif x["occurrence"] == "absent":
                            probs.append(0.0)
                        else:
                            raise ValueError(f"{gid} ({cid}): study_group optional note lacks k/n and percent")
                    if max(probs) - min(probs) > 1e-6:
                        raise ValueError(f"Conflicting study_group probabilities on {gid} {cid}: {probs}")
                    rep = max(grp, key=lambda x: (OCC_PRIORITY.get(x["occurrence"], 0), FIRM_PRIORITY.get(x["firmness"], 0)))
                    alt_g = rep["alternative_group"]
                    g_exh, res_none = alt_stats.get((rid, alt_g), ("", "")) if alt_g else ("", "")
                    sg_vectors.append({
                        "global_record_id": gid,
                        "paper_id": paper_id,
                        "record_id": rid,
                        "diagnosis_as_written": r["diagnosis_as_written"],
                        "class": r["class"],
                        "n_lesions": r["n_lesions"],
                        "canonical_id": cid,
                        "display_name": meta["display_name"],
                        "category": meta["category"],
                        "prob": f"{round(probs[0], 6)}",
                        "k": rep["k"],
                        "n": rep["n"],
                        "percent": rep["percent"],
                        "occurrence": rep["occurrence"],
                        "alternative_group": alt_g,
                        "group_exhaustive": g_exh,
                        "residual_none_prob": res_none,
                        "how_seen": how_seens,
                        "source_note_ids": note_ids,
                    })

                elif kind == "case":
                    rep = max(grp, key=lambda x: (OCC_PRIORITY.get(x["occurrence"], 0), FIRM_PRIORITY.get(x["firmness"], 0)))
                    if rep["occurrence"] not in ("present", "absent"):
                        raise ValueError(f"Unexpected occurrence '{rep['occurrence']}' on case {gid} {cid}")
                    case_vectors.append({
                        "global_record_id": gid,
                        "paper_id": paper_id,
                        "record_id": rid,
                        "diagnosis_as_written": r["diagnosis_as_written"],
                        "class": r["class"],
                        "body_site": r["body_site"],
                        "patient": r["patient"],
                        "canonical_id": cid,
                        "display_name": meta["display_name"],
                        "category": meta["category"],
                        "value": "1" if rep["occurrence"] == "present" else "0",
                        "firmness": rep["firmness"],
                        "how_seen": how_seens,
                        "source_note_ids": note_ids,
                    })

                else:  # typical_presentation or diagnostic_rule
                    rep = max(grp, key=lambda x: (OCC_PRIORITY.get(x["occurrence"], 0), FIRM_PRIORITY.get(x["firmness"], 0)))
                    agrs = [float(x["agreement"]) for x in grp if x["agreement"]]
                    max_agr = f"{max(agrs)}" if agrs else ""
                    ev_types = ";".join(sorted({x["evidence_type"] for x in grp}))
                    alt_g = next((x["alternative_group"] for x in grp if x["alternative_group"]), "")
                    prior_vectors.append({
                        "global_record_id": gid,
                        "paper_id": paper_id,
                        "record_id": rid,
                        "record_kind": kind,
                        "diagnosis_as_written": r["diagnosis_as_written"],
                        "class": r["class"],
                        "rule_name": r["rule_name"],
                        "rule_min_count": r["rule_min_count"],
                        "canonical_id": cid,
                        "display_name": meta["display_name"],
                        "category": meta["category"],
                        "occurrence": rep["occurrence"],
                        "firmness": rep["firmness"],
                        "state_code": state_code(rep["occurrence"], rep["firmness"]),
                        "alternative_group": alt_g,
                        "agreement": max_agr,
                        "evidence_type": ev_types,
                        "how_seen": how_seens,
                        "source_note_ids": note_ids,
                    })

    if unmapped:
        msg = "\n".join(f"  - {k!r}: {v}" for k, v in sorted(unmapped.items()))
        raise ValueError(f"Unmapped feature_as_written strings ({len(unmapped)}):\n{msg}")

    # Aligned morphological feature column axis across all vector matrices
    active_cids = sorted({
        row["canonical_id"]
        for row in (sg_vectors + case_vectors + prior_vectors)
    })

    # Write canonical tables & long vectors
    write_csv(
        DB_DIR / "canonical_records.csv",
        ["global_record_id", "paper_id", "record_id", "record_kind", "diagnosis_as_written",
         "class", "n_lesions", "part_of_global", "body_site", "patient", "rule_name",
         "rule_min_count", "location"],
        canonical_records,
    )
    write_csv(
        DB_DIR / "canonical_notes.csv",
        ["global_record_id", "note_id", "canonical_id", "display_name", "category", "parent_concept",
         "feature_as_written", "occurrence", "alternative_group", "firmness", "k", "n", "percent",
         "how_seen", "is_morphological", "basis", "evidence_type", "agreement", "quote", "location"],
        canonical_notes,
    )
    write_csv(
        DB_DIR / "vectors_study_groups.csv",
        ["global_record_id", "paper_id", "record_id", "diagnosis_as_written", "class", "n_lesions",
         "canonical_id", "display_name", "category", "prob", "k", "n", "percent", "occurrence",
         "alternative_group", "group_exhaustive", "residual_none_prob", "how_seen", "source_note_ids"],
        sg_vectors,
    )
    write_csv(
        DB_DIR / "vectors_cases.csv",
        ["global_record_id", "paper_id", "record_id", "diagnosis_as_written", "class", "body_site",
         "patient", "canonical_id", "display_name", "category", "value", "firmness", "how_seen",
         "source_note_ids"],
        case_vectors,
    )
    write_csv(
        DB_DIR / "vectors_priors.csv",
        ["global_record_id", "paper_id", "record_id", "record_kind", "diagnosis_as_written",
         "class", "rule_name", "rule_min_count", "canonical_id", "display_name", "category",
         "occurrence", "firmness", "state_code", "alternative_group", "agreement", "evidence_type",
         "how_seen", "source_note_ids"],
        prior_vectors,
    )

    # Wide matrices
    rec_by_gid = {r["global_record_id"]: r for r in canonical_records}

    def build_wide(vec_rows, meta_cols, val_fn):
        by_gid = defaultdict(dict)
        for v in vec_rows:
            by_gid[v["global_record_id"]][v["canonical_id"]] = val_fn(v)
        rows = []
        for gid in sorted(by_gid):
            r = rec_by_gid[gid]
            row = {c: r[c] for c in meta_cols}
            for cid in active_cids:
                row[cid] = by_gid[gid].get(cid, "")
            rows.append(row)
        return meta_cols + active_cids, rows

    sg_cols, sg_wide = build_wide(
        sg_vectors,
        ["global_record_id", "paper_id", "diagnosis_as_written", "class", "n_lesions"],
        lambda v: f"{float(v['prob']):.4f}",
    )
    write_csv(DB_DIR / "matrix_study_groups_wide.csv", sg_cols, sg_wide)

    case_cols, case_wide = build_wide(
        case_vectors,
        ["global_record_id", "paper_id", "diagnosis_as_written", "class", "body_site", "patient"],
        lambda v: v["value"],
    )
    write_csv(DB_DIR / "matrix_cases_wide.csv", case_cols, case_wide)

    prior_cols, prior_wide = build_wide(
        prior_vectors,
        ["global_record_id", "paper_id", "record_kind", "diagnosis_as_written", "class", "rule_name", "rule_min_count"],
        lambda v: v["state_code"],
    )
    write_csv(DB_DIR / "matrix_priors_wide.csv", prior_cols, prior_wide)

    # Formal machine-readable schema.json
    schema_obj = {
        "database_version": "1.0",
        "source_annotation_version": version,
        "aligned_feature_columns": len(active_cids),
        "tables": {
            "canonical_records.csv": {
                "grain": "one row per lesion record",
                "primary_key": "global_record_id",
            },
            "canonical_notes.csv": {
                "grain": "one row per extracted note mapped to canonical_id (preserves depth_location and verbatim quotes)",
                "foreign_key": "global_record_id",
            },
            "vectors_study_groups.csv": {
                "grain": "one row per (study_group record, canonical morphological feature)",
                "encoding": "empirical probability p in [0.0, 1.0]; alternative_group with group_exhaustive=false has implicit residual_none_prob = 1 - sum(k)/n",
            },
            "vectors_cases.csv": {
                "grain": "one row per (case record, canonical morphological feature)",
                "encoding": "binary 1 (present) or 0 (absent); unmentioned features absent from rows (empty in wide matrix)",
            },
            "vectors_priors.csv": {
                "grain": "one row per (typical_presentation or diagnostic_rule record, canonical morphological feature)",
                "encoding": "symbolic state_code in {present:stated, present:hedged, optional, counted, absent:stated, absent:hedged}",
            },
            "matrix_study_groups_wide.csv": {
                "shape": [len(sg_wide), len(sg_cols)],
                "aligned_feature_count": len(active_cids),
            },
            "matrix_cases_wide.csv": {
                "shape": [len(case_wide), len(case_cols)],
                "aligned_feature_count": len(active_cids),
            },
            "matrix_priors_wide.csv": {
                "shape": [len(prior_wide), len(prior_cols)],
                "aligned_feature_count": len(active_cids),
            },
        },
        "class_taxonomy": {
            "source": "ISIC 10-class level-2 metadata hierarchy + dermatopathology consensus",
            "note": "solar lentigo -> OTHER (benign epidermal/keratinocytic proliferation); lentigo simplex -> NEVUS (benign melanocytic proliferation precursor to junctional nevus)",
        },
    }
    (DB_DIR / "schema.json").write_text(json.dumps(schema_obj, indent=2) + "\n", encoding="utf-8")

    # Summary JSON & markdown
    raw_count = sum(len(m["raw_features"]) for m in concepts.values())
    top_feats = Counter(n["canonical_id"] for n in canonical_notes if n["is_morphological"] == "true").most_common(15)
    summary_obj = {
        "papers": seen_papers,
        "counts": {
            "records_total": len(canonical_records),
            "records_by_kind": dict(Counter(r["record_kind"] for r in canonical_records)),
            "records_by_class": dict(Counter(r["class"] for r in canonical_records)),
            "notes_total": len(canonical_notes),
            "notes_morphological": sum(1 for n in canonical_notes if n["is_morphological"] == "true"),
            "raw_unique_features": raw_count,
            "ontology_concepts": len(concepts),
            "active_vector_features": len(active_cids),
            "study_group_vector_rows": len(sg_vectors),
            "case_vector_rows": len(case_vectors),
            "prior_vector_rows": len(prior_vectors),
            "total_lesions_in_study_groups": sum(
                int(r["n_lesions"]) for r in canonical_records
                if r["record_kind"] == "study_group" and not r["part_of_global"]
            ),
            "total_case_lesions": sum(1 for r in canonical_records if r["record_kind"] == "case"),
        },
        "same_record_collisions_merged": collisions,
        "top_canonical_features": [
            {"canonical_id": cid, "display_name": concepts[cid]["display_name"], "note_count": cnt}
            for cid, cnt in top_feats
        ],
    }
    (DB_DIR / "summary.json").write_text(json.dumps(summary_obj, indent=2) + "\n", encoding="utf-8")

    md = [
        "# DermLitEmb Vector Database Summary (v1 / source v5)",
        "",
        f"**Papers ({len(seen_papers)}):** " + ", ".join(f"`{p}`" for p in seen_papers),
        "",
        "## Corpus & Vector Metrics",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Total records | {len(canonical_records)} ({summary_obj['counts']['records_by_kind']}) |",
        f"| Unique top-level study-group lesions | {summary_obj['counts']['total_lesions_in_study_groups']} |",
        f"| Individual case lesions | {summary_obj['counts']['total_case_lesions']} |",
        f"| Total notes (morphological / depth) | {len(canonical_notes)} ({summary_obj['counts']['notes_morphological']} / {len(canonical_notes) - summary_obj['counts']['notes_morphological']}) |",
        f"| Vocabulary compression | **{raw_count} raw strings -> {len(active_cids)} active aligned features** ({len(concepts)} ontology concepts) |",
        f"| Study-group matrix (`matrix_study_groups_wide.csv`) | {len(sg_wide)} rows x {len(active_cids)} aligned features ({len(sg_vectors)} non-empty cells) |",
        f"| Case matrix (`matrix_cases_wide.csv`) | {len(case_wide)} rows x {len(active_cids)} aligned features ({len(case_vectors)} non-empty cells) |",
        f"| Knowledge priors matrix (`matrix_priors_wide.csv`) | {len(prior_wide)} rows x {len(active_cids)} aligned features ({len(prior_vectors)} non-empty cells) |",
        f"| Same-record canonical merges | {len(collisions)} (0 study-group probability conflicts) |",
        "",
        "## Class Distribution (`canonical_records.csv`)",
        "",
        ", ".join(f"`{k}`: {v}" for k, v in sorted(summary_obj["counts"]["records_by_class"].items(), key=lambda x: -x[1])),
        "",
        "> **Verified Class Policy (ISIC-DX + Dermatopathology):** `solar lentigo` stays `OTHER` (UV-driven benign epidermal/keratinocytic proliferation related to seborrheic keratosis), while `lentigo simplex` stays `NEVUS` (benign melanocytic proliferation precursor to junctional nevus).",
        "",
        "## Vector Semantics & Usage",
        "",
        f"- **All 3 wide matrices share the exact same {len(active_cids)} aligned `canonical_id` columns**, sorted alphabetically, so vectors compare directly across study groups, cases, and clinical priors (`Unmentioned` = empty cell `\"\"`).",
        "- **`study_group` vectors (`prob` in `[0, 1]`):** Exact `k/n` frequencies (never combinatorially expanded). Mutually exclusive `alternative_group`s with `sum(k) < n` carry `group_exhaustive=false` and `residual_none_prob = 1 - sum(k)/n` (`\"at most one\"`).",
        "- **`case` vectors (`value` in `{0, 1}`):** Patient-level observations (`1` = present, `0` = absent, empty = unmentioned).",
        "- **`prior` vectors (`state_code`):** Qualitative clinical consensus/textbook/rule descriptions (`present:stated`, `present:hedged`, `optional`, `counted`, `absent:stated`, `absent:hedged`).",
        "",
        "```python",
        "import pandas as pd",
        "sg = pd.read_csv('database/matrix_study_groups_wide.csv')",
        "cases = pd.read_csv('database/matrix_cases_wide.csv')",
        "priors = pd.read_csv('database/matrix_priors_wide.csv')",
        "```",
    ]
    (DB_DIR / "DATABASE_SUMMARY.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Built database/ cleanly: {len(canonical_records)} records, {len(canonical_notes)} notes, "
          f"{raw_count} raw -> {len(active_cids)} aligned vector features ({len(collisions)} clean merges).")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", default="v5", help="annotation version folder (default: v5)")
    args = ap.parse_args()
    try:
        build(args.version)
    except ValueError as e:
        sys.exit(f"ERROR: {e}")


if __name__ == "__main__":
    main()
