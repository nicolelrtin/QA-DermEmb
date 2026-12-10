"""Mechanical checks for annotations made with the skill (skill/lesion-record-annotation, version 5).

Run from this folder:
    ../../.venv/bin/python check_records.py                 # final tables, annotations/<paper>/v5/
    ../../.venv/bin/python check_records.py --stage reader  # the reader's tables before review
    ../../.venv/bin/python check_records.py --version v5 pusiol2015_meltump_case_series

Problems (exit status 1 if any paper has one):
  - a quote or source_quote that does not occur in the paper's text;
  - a record with no diagnosis, or no clinic-visible note; feature text that is a pointer;
  - a cell outside its allowed values, or columns that disagree with each other;
  - percent that is not a bare number from 0 to 100 (no % sign);
  - alternative_group on a note that is not optional, or a group with fewer than 2 notes;
  - a diagnostic rule with neither rule_min_count nor a counted feature;
  - a class that differs from the exact entry for the diagnosis in class_map.csv.
Warnings (printed, not failures):
  - feature wording that looks like histology or a stain;
  - an absent note on a study group with no k and n, although the group's size is known;
  - the same feature twice on one record;
  - consensus with no agreement and no panel, vote or recommendation wording in the quote;
  - the old word "required" in reader_comment (outside quotations of the paper);
  - body_site longer than 60 characters;
  - a case without body_site or patient when other cases of the paper have them;
  - a class that differs from the class_map.csv entry the diagnosis contains, or a class
    other than OTHER for a diagnosis with no entry.

A quote may come from text/<paper>.txt or text/<paper>.tables.txt (written by extract_text.py).
Before comparing, both sides are put in Unicode compatibility form (ligatures spelled out),
curly quotes made straight, every hyphen, dash, soft hyphen and the 1996 scan's "¬" dropped
(so a word broken over a line still matches), and white space ignored altogether (the
recognition layer of a scan often runs two words together: "ofpigmentation"). Nothing else is
forgiven: every letter, digit and punctuation mark of a quote must be in the text, in order.
"""
import argparse
import csv
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

from classes import codes, lookup
from versions import current, papers

HERE = Path(__file__).parent

RECORD_COLS = ["record_id", "paper_id", "record_kind", "diagnosis_as_written", "class", "n_lesions",
               "part_of", "body_site", "patient", "rule_name", "rule_min_count", "quote", "location",
               "reader_comment"]
NOTE_COLS = ["note_id", "record_id", "feature_as_written", "occurrence", "alternative_group", "firmness",
             "k", "n", "percent", "how_seen", "basis", "evidence_type", "reason_as_written", "agreement",
             "quote", "source_quote", "location", "reader_comment"]
KINDS = {"case", "study_group", "typical_presentation", "diagnostic_rule"}
CLASSES = codes()
OCCURRENCE = {"present", "optional", "absent"}
FIRMNESS = {"stated", "hedged"}
HOW_SEEN = {"naked_eye", "clinical_imaging", "dermoscopy", "examination", "history", "depth_location"}
CLINIC_VISIBLE = {"naked_eye", "clinical_imaging", "dermoscopy", "examination"}
BASIS = {"direct", "resolved_reference", "explicit_parent"}
EVIDENCE = {"observational", "mechanistic", "causal", "consensus"}
GROUP = re.compile(r"[a-z][a-z0-9_]*")
PERCENT = re.compile(r"\d+(\.\d+)?")
CONSENSUS_WORDS = re.compile(r"vot|panel|delphi|consensus|recommend|agree|expert|round", re.I)
STALE = re.compile(r"\brequired\b", re.I)
QUOTED = re.compile(r"'[^']*'|\"[^\"]*\"|“[^”]*”|‘[^’]*’")


def stale(comment):
    """The old occurrence value 'required' in a comment, outside quotations of the paper."""
    return bool(STALE.search(QUOTED.sub("", comment or "")))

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
QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "“": '"', "”": '"', "„": '"', "′": "'", "″": '"'})


def squash(s):
    """The form in which quotes and text are compared (see the module docstring)."""
    s = unicodedata.normalize("NFKC", s or "").translate(QUOTES)
    return re.sub(r"[\s\-\u2010-\u2015\u2212\u00ac\u00ad]+", "", s)


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        cleaned = [{k: ("" if v is None else v) for k, v in row.items() if k is not None} for row in reader]
        return reader.fieldnames or [], cleaned


def is_int(s):
    return bool(re.fullmatch(r"\d+", s or ""))


def paper_text(paper):
    text = squash((HERE / "text" / f"{paper}.txt").read_text(encoding="utf-8"))
    tables = HERE / "text" / f"{paper}.tables.txt"
    if tables.exists():
        text += "\n" + squash(tables.read_text(encoding="utf-8"))
    return text


def check_paper(folder, paper):
    problems, warnings = [], []
    text = paper_text(paper)
    rcols, records = rows(folder / "records.csv")
    ncols, notes = rows(folder / "notes.csv")
    for name, cols, want in (("records", rcols, RECORD_COLS), ("notes", ncols, NOTE_COLS)):
        if cols != want:
            problems.append(f"{name}.csv: columns differ from the skill "
                            f"(missing {sorted(set(want) - set(cols))}, extra {sorted(set(cols) - set(want))}, "
                            f"or in another order)")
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
    kind_of = {r["record_id"]: r["record_kind"] for r in records}
    size_of = {r["record_id"]: r["n_lesions"] for r in records}

    def quote_ok(q):
        q = squash(q)
        return bool(q) and q in text

    cases = [r for r in records if r["record_kind"] == "case"]
    for r in records:
        rid = r["record_id"]
        kind = r["record_kind"]
        if r["paper_id"] != paper:
            problems.append(f"record {rid}: paper_id '{r['paper_id']}' is not the folder's '{paper}'")
        if kind not in KINDS:
            problems.append(f"record {rid}: record_kind '{kind}'")
        if not r["diagnosis_as_written"].strip():
            problems.append(f"record {rid}: no diagnosis")
        if r["class"] not in CLASSES:
            problems.append(f"record {rid}: class '{r['class']}'")
        else:
            want, how = lookup(r["diagnosis_as_written"])
            if want != r["class"]:
                msg = f"record {rid}: class {r['class']}, but class_map.csv gives {want} ({how})"
                (problems if how == "exact" else warnings).append(msg)
        if not quote_ok(r["quote"]):
            problems.append(f"record {rid}: quote not found in text")
        if kind == "case" and r["n_lesions"] != "1":
            problems.append(f"record {rid}: a case must have n_lesions 1")
        if kind == "study_group" and not is_int(r["n_lesions"]):
            problems.append(f"record {rid}: a study group needs n_lesions")
        if r["part_of"] and r["part_of"] not in by_record:
            problems.append(f"record {rid}: part_of '{r['part_of']}' is not a record")
        if len(r["body_site"]) > 60:
            warnings.append(f"record {rid}: body_site is {len(r['body_site'])} characters; site names only")
        if stale(r["reader_comment"]):
            warnings.append(f"record {rid}: reader_comment uses the old word 'required'")
        if kind == "case":
            for col in ("body_site", "patient"):
                if not r[col].strip() and any(c[col].strip() for c in cases):
                    warnings.append(f"record {rid}: case without {col}, though other cases of the paper have one")
        mine = by_record.get(rid, [])
        if not any(n["how_seen"] in CLINIC_VISIBLE for n in mine):
            problems.append(f"record {rid}: no clinic-visible note")
        counted = [n for n in mine if n["occurrence"] == "counted"]
        if kind == "diagnostic_rule":
            if counted and not is_int(r["rule_min_count"]):
                problems.append(f"record {rid}: counted features need rule_min_count")
            if is_int(r["rule_min_count"]) and int(r["rule_min_count"]) > len(counted):
                problems.append(f"record {rid}: rule_min_count exceeds the counted features")
            if not counted and not is_int(r["rule_min_count"]):
                problems.append(f"record {rid}: a diagnostic rule with no combining logic "
                                "(no rule_min_count and no counted feature); make it a typical presentation")
        else:
            if counted:
                problems.append(f"record {rid}: 'counted' is only for a diagnostic rule")
            if r["rule_name"] or r["rule_min_count"]:
                problems.append(f"record {rid}: rule columns filled for a {kind}")
        groups = Counter(n["alternative_group"] for n in mine if n["alternative_group"])
        for g, size in groups.items():
            if size < 2:
                problems.append(f"record {rid}: alternative_group '{g}' has only one note")
        seen = Counter(squash(n["feature_as_written"]).lower() for n in mine)
        for feat, times in seen.items():
            if times > 1:
                warnings.append(f"record {rid}: feature '{feat}' written {times} times")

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
        g = r["alternative_group"]
        if g:
            if not GROUP.fullmatch(g):
                problems.append(f"note {nid}: alternative_group '{g}' is not a snake_case label")
            if r["occurrence"] != "optional":
                problems.append(f"note {nid}: alternative_group on a '{r['occurrence']}' note; only optional notes form groups")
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
        if r["percent"]:
            p = r["percent"].strip()
            if not PERCENT.fullmatch(p) or not 0 <= float(p) <= 100:
                problems.append(f"note {nid}: percent '{r['percent']}' is not a bare number from 0 to 100")
        if (r["k"] or r["percent"]) and r["firmness"] != "stated":
            problems.append(f"note {nid}: a count or percent makes firmness 'stated'")
        if r["agreement"]:
            try:
                ok = 0 <= float(r["agreement"]) <= 1
            except ValueError:
                ok = False
            if not ok:
                problems.append(f"note {nid}: agreement '{r['agreement']}' is not a fraction from 0 to 1")
        if r["evidence_type"] in ("mechanistic", "causal") and not r["reason_as_written"].strip():
            problems.append(f"note {nid}: {r['evidence_type']} without reason_as_written")
        if r["evidence_type"] == "consensus" and not r["agreement"] and not CONSENSUS_WORDS.search(r["quote"]):
            warnings.append(f"note {nid}: consensus with no agreement and no panel or vote wording in the quote")
        if (kind_of.get(r["record_id"]) == "study_group" and r["occurrence"] == "absent"
                and not (r["k"] or r["percent"]) and is_int(size_of.get(r["record_id"], ""))):
            warnings.append(f"note {nid}: absent on a study group of {size_of[r['record_id']]} without k and n")
        if stale(r["reader_comment"]):
            warnings.append(f"note {nid}: reader_comment uses the old word 'required'")
    return records, notes, problems, warnings


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", default="", help="reader: check process/reader, the tables before review (default: the final tables)")
    ap.add_argument("--version", default="", help="folder to check (default: v5)")
    ap.add_argument("papers", nargs="*", help="paper ids (default: all)")
    args = ap.parse_args()
    bad = 0
    for folder in papers(args.papers):
        base = current(folder, args.version)
        target = base / "process" / args.stage if args.stage else base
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
