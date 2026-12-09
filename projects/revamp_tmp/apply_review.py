"""Apply a reviewer's verdicts and additions to a reader's tables (skill version 5).

Run from this folder:  ../../.venv/bin/python apply_review.py [--version v5] [paper ids]

Works in annotations/<paper>/v5/:
Reads   process/reader/records.csv, notes.csv
        process/review/verdicts.csv    one row per record and note of the reader's tables
        process/review/additions.csv   rows the reader missed (optional; see below)
Writes  records.csv, notes.csv
        annotations/REVIEW_EXCEPTIONS.md   every escalated row of the papers processed, one table

Verdicts (see skill/lesion-record-annotation/REVIEWER.md):
  keep      leaves the row as it is
  fix       changes the named columns ("col=value ;; col=value")
  delete    removes the row; deleting a record removes its notes
  escalate  applies the fix given as the default and keeps the row, and lists it in
            REVIEW_EXCEPTIONS.md with its category (contradiction, deadlock or schema_gap)
A row with no verdict is removed (unsupported means deleted) and is reported. A record left
with no clinic-visible note is removed.

No rubber stamps: a keep whose reason calls the row uncertain, unclear or questionable is
refused, and nothing is written for that paper until the reviewer turns it into a fix, a
delete or an escalation.

additions.csv has a first column `table` (records or notes), then every column of
records.csv, then the columns of notes.csv that records.csv does not have. A records row
fills the record columns, a notes row the note columns. Ids must not already be in use; a
note may belong to a record of the reader's tables or to an added record.
"""
import argparse
import csv
import re
import sys
from pathlib import Path

from check_records import NOTE_COLS, RECORD_COLS
from versions import current, papers

HERE = Path(__file__).parent
CLINIC_VISIBLE = {"naked_eye", "clinical_imaging", "dermoscopy", "examination"}
VERDICTS = {"keep", "fix", "delete", "escalate"}
CATEGORIES = {"contradiction", "deadlock", "schema_gap"}
DOUBT = re.compile(r"\b(uncertain|unsure|not sure|unclear|questionable|doubtful|ambiguous|may be wrong|could be wrong)\b|\?", re.I)
ADDITION_COLS = ["table"] + RECORD_COLS + [c for c in NOTE_COLS if c not in RECORD_COLS]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(path, cols, table):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(table)


def apply_fix(row, key, cols, text, log):
    for part in text.split(";;"):
        if not part.strip():
            continue
        col, _, val = part.partition("=")
        col = col.strip()
        if col not in cols or col == key:
            log.append(f"{row[key]}: fix names unknown column '{col}', ignored")
            continue
        row[col] = val.strip()


def apply(table, key, cols, verdicts, log):
    out = []
    for row in table:
        v = verdicts.get(row[key])
        if v is None:
            log.append(f"{row[key]}: no verdict, removed")
            continue
        verdict = v["verdict"].strip()
        if verdict == "delete":
            continue
        if verdict in ("fix", "escalate"):
            apply_fix(row, key, cols, v.get("fix", ""), log)
        elif verdict != "keep":
            log.append(f"{row[key]}: verdict '{verdict}', removed")
            continue
        out.append(row)
    return out


def refusals(vrows):
    """Verdict rows that break the reviewer's rules: rubber stamps and bad escalations."""
    out = []
    for v in vrows:
        verdict = v["verdict"].strip()
        if verdict not in VERDICTS:
            out.append(f"{v['id']}: verdict '{verdict}' is not one of {sorted(VERDICTS)}")
        if verdict == "keep" and DOUBT.search(v.get("reason", "")):
            out.append(f"{v['id']}: keep with a doubtful reason ('{v['reason']}'); give a fix, a delete or an escalation")
        if verdict in ("fix", "delete", "escalate") and not v.get("reason", "").strip():
            out.append(f"{v['id']}: {verdict} without a reason")
        if verdict == "escalate" and v.get("category", "").strip() not in CATEGORIES:
            out.append(f"{v['id']}: escalate needs category {sorted(CATEGORIES)}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", default="", help="folder to work in (default: v5)")
    ap.add_argument("papers", nargs="*")
    args = ap.parse_args()
    exceptions, failed = [], False
    for folder in papers(args.papers):
        base = current(folder, args.version)
        review = base / "process" / "review"
        if not (review / "verdicts.csv").exists():
            continue
        _, vrows = read(review / "verdicts.csv")
        bad = refusals(vrows)
        if bad:
            failed = True
            print(f"{folder.name}: verdicts refused, nothing written")
            for line in bad:
                print("   -", line)
            continue
        verdicts = {v["id"].strip(): v for v in vrows}
        rcols, records = read(base / "process" / "reader" / "records.csv")
        ncols, notes = read(base / "process" / "reader" / "notes.csv")
        log = []
        n_rec, n_note = len(records), len(notes)
        records = apply(records, "record_id", rcols, verdicts, log)
        kept = {r["record_id"] for r in records}
        notes = [n for n in notes if n["record_id"] in kept]
        notes = apply(notes, "note_id", ncols, verdicts, log)
        added_r = added_n = 0
        if (review / "additions.csv").exists():
            _, adds = read(review / "additions.csv")
            used = {r["record_id"] for r in records} | {n["note_id"] for n in notes} | set(verdicts)
            for a in adds:
                table = a.get("table", "").strip()
                key = "record_id" if table == "records" else "note_id" if table == "notes" else None
                if key is None:
                    log.append(f"addition with table '{table}', ignored")
                    continue
                if a[key] in used:
                    log.append(f"addition {a[key]}: id already in use, ignored")
                    continue
                used.add(a[key])
                row = {c: a.get(c, "") for c in (rcols if table == "records" else ncols)}
                if table == "records":
                    records.append(row)
                    added_r += 1
                else:
                    notes.append(row)
                    added_n += 1
            known = {r["record_id"] for r in records}
            for n in notes:
                if n["record_id"] not in known:
                    log.append(f"{n['note_id']}: added to unknown record {n['record_id']}")
        visible = {n["record_id"] for n in notes if n["how_seen"] in CLINIC_VISIBLE}
        for r in records:
            if r["record_id"] not in visible:
                log.append(f"{r['record_id']}: no clinic-visible note left, removed")
        records = [r for r in records if r["record_id"] in visible]
        notes = [n for n in notes if n["record_id"] in visible]
        write(base / "records.csv", rcols, records)
        write(base / "notes.csv", ncols, notes)
        print(f"{folder.name}: records {n_rec} to {len(records)} ({added_r} added), "
              f"notes {n_note} to {len(notes)} ({added_n} added)")
        for line in log:
            print("   -", line)
        for v in vrows:
            if v["verdict"].strip() == "escalate":
                exceptions.append((folder.name, v))
    if exceptions or not failed:
        version = args.version or current(Path("x")).name
        lines = [f"# Review exceptions, skill {version}", "",
                 "Rows the reviewers could not settle with the default policy of SKILL.md. The default in the",
                 "fifth column is already applied in the tables; write approve, or the value you want instead.", "",
                 "| paper_id | row_id | category | concise_issue | default_applied | approve_or_override |",
                 "|---|---|---|---|---|---|"]
        for paper, v in exceptions:
            cells = [paper, v["id"], v.get("category", ""), v.get("reason", ""), v.get("fix", "") or "kept as read", ""]
            lines.append("| " + " | ".join(c.replace("|", "/").replace("\n", " ") for c in cells) + " |")
        if not exceptions:
            lines.append("| (none) | | | | | |")
        (HERE / "annotations" / "REVIEW_EXCEPTIONS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"REVIEW_EXCEPTIONS.md: {len(exceptions)} rows")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
