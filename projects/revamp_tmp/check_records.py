"""Mechanical checks for annotations made with the skill (skill/lesion-record-annotation).

Run from this folder:
    ../../.venv/bin/python check_records.py                 # final tables of each paper's latest dated folder
    ../../.venv/bin/python check_records.py --version 2026-12-04_reading_skill_v3   # an earlier set
    ../../.venv/bin/python check_records.py --stage reader  # the reader's tables before review

Checks, per paper:
  1. every quote and source_quote occurs in the paper's text;
  2. every record has a diagnosis and at least one clinic-visible note;
  3. no feature text is an unresolved reference ("the previous criteria");
  4. every cell holds an allowed value, and the columns that depend on each other agree.
Warnings (not failures): feature wording that looks like histology or a stain.

A quote may come from text/<paper>.txt or, for tables, text/<paper>.tables.txt.
Whitespace is collapsed before comparing. The soft-hyphen mark of the 1996 scan
("net¬ work") is removed from both sides. Nothing else is forgiven.
Exit status is 1 if any paper has a problem.
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

from versions import current, papers

HERE = Path(__file__).parent

RECORD_COLS = ["record_id", "paper_id", "record_kind", "diagnosis_as_written", "class", "n_lesions",
               "part_of", "body_site", "patient", "rule_name", "rule_min_count", "quote", "location",
               "reader_comment"]
NOTE_COLS = ["note_id", "record_id", "feature_as_written", "occurrence", "firmness", "k", "n", "percent",
             "how_seen", "basis", "evidence_type", "reason_as_written", "agreement", "quote",
             "source_quote", "location", "reader_comment"]
KINDS = {"case", "study_group", "typical_presentation", "diagnostic_rule"}
CLASSES = {"NEVUS", "DF", "VASC", "FLAT_PIG", "INDET_EPI", "INDET_MEL", "INFLAM", "BCC", "SCC", "MEL", "OTHER"}
OCCURRENCE = {"present", "optional", "absent"}
FIRMNESS = {"stated", "hedged"}
HOW_SEEN = {"naked_eye", "clinical_imaging", "dermoscopy", "examination", "history", "depth_location"}
CLINIC_VISIBLE = {"naked_eye", "clinical_imaging", "dermoscopy", "examination"}
BASIS = {"direct", "resolved_reference", "explicit_parent"}
EVIDENCE = {"observational", "mechanistic", "causal", "consensus"}

# Feature text that points at other text instead of naming a feature.
POINTER = re.compile(
    r"\b(previous(ly)?\s+(\w+\s+)?(mentioned|described|listed|named|criteria|features|findings|signs)|"
    r"aforementioned|above|mentioned|former|latter|these|those|such|same|said|"
    r"(most|any|some|all|none|one) of (the|its|their)|other (criteria|features)|"
    r"(the|\d+|two|three|nine) (positive |negative |diagnostic |dermatoscopic |dermoscopic |melanoma )*(criteria|features|characteristics))\b",
    re.I)
# Wording that suggests the feature needs a biopsy. A warning only.
HISTOLOGY = re.compile(
    r"histolog|histopath|immuno|cytolog|mitos|mitotic|breslow|spindle|stroma|melanocytes|keratinocytes|"
    r"\b(S100|SOX10|MART-?1|HMB-?45|PRAME|Ki-?67|BRAF|EMA|CD34|GLUT-?1|p16|p53|BAP1)\b|"
    r"rete ridge|pagetoid|growth phase|lymphoid|fascicle|atypia|biopsy", re.I)


def squash(s):
    s = re.sub("¬\\s*", "", s or "")
    return re.sub(r"\s+", " ", s).strip()


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)


def is_int(s):
    return bool(re.fullmatch(r"\d+", s or ""))


def check_paper(folder, paper):
    problems, warnings = [], []
    text = squash((HERE / "text" / f"{paper}.txt").read_text(encoding="utf-8"))
    tables = HERE / "text" / f"{paper}.tables.txt"  # tables re-extracted one column at a time, if present
    if tables.exists():
        text += " \n " + squash(tables.read_text(encoding="utf-8"))
    rcols, records = rows(folder / "records.csv")
    ncols, notes = rows(folder / "notes.csv")
    for name, cols, want in (("records", rcols, RECORD_COLS), ("notes", ncols, NOTE_COLS)):
        if cols != want:
            problems.append(f"{name}.csv: columns differ from the skill "
                            f"(missing {sorted(set(want) - set(cols))}, extra {sorted(set(cols) - set(want))})")
    if problems:
        return records, notes, problems, warnings
    ids = [r["record_id"] for r in records]
    for i, n in Counter(ids).items():
        if n > 1:
            problems.append(f"record {i}: id used {n} times")
    for i, n in Counter(r["note_id"] for r in notes).items():
        if n > 1:
            problems.append(f"note {i}: id used {n} times")
    by_record = {i: [] for i in ids}
    for r in notes:
        if r["record_id"] in by_record:
            by_record[r["record_id"]].append(r)
        else:
            problems.append(f"note {r['note_id']}: unknown record {r['record_id']}")

    def quote_ok(q):
        q = squash(q)
        return bool(q) and q in text

    for r in records:
        rid = r["record_id"]
        kind = r["record_kind"]
        if kind not in KINDS:
            problems.append(f"record {rid}: record_kind '{kind}'")
        if not r["diagnosis_as_written"].strip():
            problems.append(f"record {rid}: no diagnosis")
        if r["class"] not in CLASSES:
            problems.append(f"record {rid}: class '{r['class']}'")
        if not quote_ok(r["quote"]):
            problems.append(f"record {rid}: quote not found in text")
        if kind == "case" and r["n_lesions"] != "1":
            problems.append(f"record {rid}: a case must have n_lesions 1")
        if kind == "study_group" and not is_int(r["n_lesions"]):
            problems.append(f"record {rid}: a study group needs n_lesions")
        if r["part_of"] and r["part_of"] not in by_record:
            problems.append(f"record {rid}: part_of '{r['part_of']}' is not a record")
        mine = by_record.get(rid, [])
        if not any(n["how_seen"] in CLINIC_VISIBLE for n in mine):
            problems.append(f"record {rid}: no clinic-visible note")
        counted = [n for n in mine if n["occurrence"] == "counted"]
        if kind == "diagnostic_rule":
            if counted and not is_int(r["rule_min_count"]):
                problems.append(f"record {rid}: counted features need rule_min_count")
            if is_int(r["rule_min_count"]) and int(r["rule_min_count"]) > len(counted):
                problems.append(f"record {rid}: rule_min_count exceeds the counted features")
        else:
            if counted:
                problems.append(f"record {rid}: 'counted' is only for a diagnostic rule")
            if r["rule_name"] or r["rule_min_count"]:
                problems.append(f"record {rid}: rule columns filled for a {kind}")

    for r in notes:
        nid = r["note_id"]
        feat = r["feature_as_written"].strip()
        if not feat:
            problems.append(f"note {nid}: empty feature")
        elif POINTER.search(feat):
            problems.append(f"note {nid}: feature text is an unresolved reference: '{feat}'")
        elif HISTOLOGY.search(feat):
            warnings.append(f"note {nid}: feature wording may need a biopsy: '{feat}'")
        if r["occurrence"] not in OCCURRENCE | {"counted"}:
            problems.append(f"note {nid}: occurrence '{r['occurrence']}'")
        for col, allowed in (("firmness", FIRMNESS), ("how_seen", HOW_SEEN), ("basis", BASIS),
                             ("evidence_type", EVIDENCE)):
            if r[col] not in allowed:
                problems.append(f"note {nid}: {col} '{r[col]}'")
        if not quote_ok(r["quote"]):
            problems.append(f"note {nid}: quote not found in text")
        if r["basis"] in ("resolved_reference", "explicit_parent"):
            if not quote_ok(r["source_quote"]):
                problems.append(f"note {nid}: source_quote not found in text")
        elif r["source_quote"].strip():
            problems.append(f"note {nid}: source_quote given for a direct note")
        if r["k"] or r["n"]:
            if not (is_int(r["k"]) and is_int(r["n"])) or int(r["k"]) > int(r["n"]):
                problems.append(f"note {nid}: k '{r['k']}' of n '{r['n']}'")
            else:
                k, n = int(r["k"]), int(r["n"])
                want = "absent" if k == 0 else "present" if k == n else "optional"
                if r["occurrence"] != want:
                    problems.append(f"note {nid}: {k} of {n} should be '{want}', not '{r['occurrence']}'")
        if r["agreement"]:
            try:
                ok = 0 <= float(r["agreement"]) <= 1
            except ValueError:
                ok = False
            if not ok:
                problems.append(f"note {nid}: agreement '{r['agreement']}' is not a fraction from 0 to 1")
        if r["evidence_type"] in ("mechanistic", "causal") and not r["reason_as_written"].strip():
            problems.append(f"note {nid}: {r['evidence_type']} without reason_as_written")
    return records, notes, problems, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", default="", help="subfolder to check, e.g. reader (default: the final tables)")
    ap.add_argument("--version", default="", help="dated folder to check (default: each paper's latest)")
    ap.add_argument("papers", nargs="*", help="paper ids (default: all)")
    args = ap.parse_args()
    bad = 0
    for folder in papers(args.papers):
        base = current(folder, args.version)
        if base is None:
            print(f"\n{folder.name}\n  no dated folder")
            continue
        target = base / args.stage if args.stage else base
        print(f"\n{folder.name}  ({target.relative_to(HERE)})")
        if not (target / "notes.csv").exists():
            print("  not read yet")
            continue
        records, notes, problems, warnings = check_paper(target, folder.name)
        print("  records:", len(records), dict(Counter(r["record_kind"] for r in records)))
        print("  notes:", len(notes))
        for col in ("occurrence", "firmness", "how_seen", "basis", "evidence_type"):
            print(f"    {col}:", dict(Counter(r.get(col, "") for r in notes)))
        print("  problems:", len(problems))
        for p in problems:
            print("   -", p)
        if warnings:
            print("  warnings:", len(warnings))
            for w in warnings:
                print("   -", w)
        bad += bool(problems)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
