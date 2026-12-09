"""Check the readers' tables: every quote must occur in the paper's text.

Run from this folder:  ../../.venv/bin/python check_quotes.py
Whitespace is collapsed before comparing; nothing else is forgiven.

This script checks the first reading only (instructions beta 1), whose tables are in
annotations/<paper id>/2026-12-01_reading_beta1/. Later readings are checked by check_records.py.
"""
import csv
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
FIRST = "2026-12-01_reading_beta1"
RECORD_KINDS = {"case", "study_group", "typical_presentation"}
VALUES = {"present", "absent", "k_of_n"}
FIRMNESS = {"plain", "hedged"}
EVIDENCE = {"observational", "mechanistic", "causal", "consensus"}
HOW_SEEN = {"naked_eye", "dermoscopy", "histopathology", "other"}


def squash(s):
    return re.sub(r"\s+", " ", s).strip()


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


for paper_folder in sorted((HERE / "annotations").iterdir()):
    paper, folder = paper_folder.name, paper_folder / FIRST
    if not paper_folder.is_dir():
        continue
    if not (folder / "notes.csv").exists():
        print(f"\n{paper}\n  not read yet")
        continue
    text = squash((HERE / "text" / f"{paper}.txt").read_text(encoding="utf-8"))
    records = rows(folder / "lesion_records.csv")
    notes = rows(folder / "notes.csv")
    ids = {r["record_id"] for r in records}
    problems = []
    for table, name, key in ((records, "lesion_records", "record_id"), (notes, "notes", "note_id")):
        for r in table:
            q = squash(r["quote"])
            if not q:
                problems.append(f"{name} {r[key]}: empty quote")
            elif q not in text:
                problems.append(f"{name} {r[key]}: quote not found in text")
    for r in records:
        if r["record_kind"] not in RECORD_KINDS:
            problems.append(f"lesion_records {r['record_id']}: kind '{r['record_kind']}'")
    for r in notes:
        if r["record_id"] not in ids:
            problems.append(f"notes {r['note_id']}: unknown record {r['record_id']}")
        for col, allowed in (("value", VALUES), ("firmness", FIRMNESS),
                             ("evidence_type", EVIDENCE), ("how_seen", HOW_SEEN)):
            if r[col] not in allowed:
                problems.append(f"notes {r['note_id']}: {col} '{r[col]}'")
    print(f"\n{paper}")
    print("  lesion records:", dict(Counter(r["record_kind"] for r in records)))
    print("  notes:", len(notes))
    for col in ("value", "firmness", "evidence_type", "how_seen", "cited"):
        print(f"    {col}:", dict(Counter(r[col] for r in notes)))
    print("  problems:", len(problems))
    for p in problems:
        print("   -", p)
