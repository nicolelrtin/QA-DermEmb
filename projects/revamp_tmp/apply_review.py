"""Apply a reviewer's verdicts to a reader's tables.

Run from this folder:  ../../.venv/bin/python apply_review.py [--version <dated folder>] [paper ids]

Works in each paper's latest dated folder, annotations/<paper>/<date>_<description>/ (see versions.py):
Reads   reader/records.csv, notes.csv
        review/verdicts.csv   (see skill/lesion-record-annotation/REVIEWER.md)
Writes  records.csv, notes.csv

keep leaves a row as it is; fix changes the named columns; delete removes the row.
Deleting a record removes its notes. A record left with no clinic-visible note is removed.
A row with no verdict is removed too (unsupported means deleted) and is reported.
"""
import argparse
import csv
from pathlib import Path

from versions import current, papers

HERE = Path(__file__).parent
CLINIC_VISIBLE = {"naked_eye", "clinical_imaging", "dermoscopy", "examination"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(path, cols, table):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(table)


def apply(table, key, cols, verdicts, log):
    out = []
    for row in table:
        v = verdicts.get(row[key])
        if v is None:
            log.append(f"{row[key]}: no verdict, removed")
            continue
        if v["verdict"] == "delete":
            continue
        if v["verdict"] == "fix":
            for part in v["fix"].split(";;"):
                if not part.strip():
                    continue
                col, _, val = part.partition("=")
                col = col.strip()
                if col not in cols or col == key:
                    log.append(f"{row[key]}: fix names unknown column '{col}', ignored")
                    continue
                row[col] = val.strip()
        elif v["verdict"] != "keep":
            log.append(f"{row[key]}: verdict '{v['verdict']}', removed")
            continue
        out.append(row)
    return out


ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
ap.add_argument("--version", default="", help="dated folder to work in (default: each paper's latest)")
ap.add_argument("papers", nargs="*")
args = ap.parse_args()
for folder in papers(args.papers):
    v3 = current(folder, args.version)
    if v3 is None or not (v3 / "review" / "verdicts.csv").exists():
        continue
    _, vrows = read(v3 / "review" / "verdicts.csv")
    verdicts = {v["id"].strip(): v for v in vrows}
    rcols, records = read(v3 / "reader" / "records.csv")
    ncols, notes = read(v3 / "reader" / "notes.csv")
    log = []
    n_rec, n_note = len(records), len(notes)
    records = apply(records, "record_id", rcols, verdicts, log)
    kept = {r["record_id"] for r in records}
    notes = [n for n in notes if n["record_id"] in kept]
    notes = apply(notes, "note_id", ncols, verdicts, log)
    visible = {n["record_id"] for n in notes if n["how_seen"] in CLINIC_VISIBLE}
    for r in records:
        if r["record_id"] not in visible:
            log.append(f"{r['record_id']}: no clinic-visible note left, removed")
    records = [r for r in records if r["record_id"] in visible]
    notes = [n for n in notes if n["record_id"] in visible]
    write(v3 / "records.csv", rcols, records)
    write(v3 / "notes.csv", ncols, notes)
    print(f"{folder.name}: records {n_rec} to {len(records)}, notes {n_note} to {len(notes)}")
    for line in log:
        print("   -", line)
