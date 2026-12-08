"""Apply a reviewer's verdicts to a reader's tables (version 3).

Run from this folder:  ../../.venv/bin/python apply_review.py [paper ids]

Reads   annotations/<paper>/v3/reader/records.csv, notes.csv
        annotations/<paper>/v3/review/verdicts.csv   (see skill/lesion-record-annotation/REVIEWER.md)
Writes  annotations/<paper>/v3/records.csv, notes.csv

keep leaves a row as it is; fix changes the named columns; delete removes the row.
Deleting a record removes its notes. A record left with no clinic-visible note is removed.
A row with no verdict is removed too (unsupported means deleted) and is reported.
"""
import csv
import sys
from pathlib import Path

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


for folder in sorted((HERE / "annotations").iterdir()):
    if not folder.is_dir() or (sys.argv[1:] and folder.name not in sys.argv[1:]):
        continue
    v3 = folder / "v3"
    if not (v3 / "review" / "verdicts.csv").exists():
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
