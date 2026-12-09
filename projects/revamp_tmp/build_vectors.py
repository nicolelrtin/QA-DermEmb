"""Write each paper's compact vector table: one row per feature of a record, nothing expanded.

Run from this folder:  ../../.venv/bin/python build_vectors.py [--version <dated folder>] [paper ids]

Reads   records.csv and notes.csv in each paper's latest dated folder (see versions.py)
Writes  vectors.csv in the same folder

A record is one sparse vector. Each feature is present, absent, optional (may or may not be
there) or counted (one of the features a diagnostic rule counts). The column n_combinations
says how many full vectors the record stands for: 2 to the power of its optional features, or,
for a rule, the number of sets of counted features that reach rule_min_count.

Nothing is expanded here (decision of 2026-12-08: the stored tables stay compact).
expand_vectors.py generates the combinations when they are needed, all of them or a sample.
Notes with how_seen = depth_location are left out (not morphological).
"""
import argparse
import csv
from math import comb

from versions import current, papers

OUT_COLS = ["paper_id", "record_id", "record_kind", "diagnosis_as_written", "class", "rule_min_count",
            "n_combinations", "feature_as_written", "value", "firmness", "k", "n", "percent", "how_seen", "note_id"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def n_combinations(record, notes):
    if record["record_kind"] == "diagnostic_rule":
        free = sum(n["occurrence"] == "counted" for n in notes)
        kmin = int(record["rule_min_count"] or 0)
    else:
        free, kmin = sum(n["occurrence"] == "optional" for n in notes), 0
    return sum(comb(free, j) for j in range(kmin, free + 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", default="", help="dated folder to work in (default: each paper's latest)")
    ap.add_argument("papers", nargs="*")
    args = ap.parse_args()
    for folder in papers(args.papers):
        base = current(folder, args.version)
        if base is None or not (base / "notes.csv").exists():
            continue
        records, notes = read(base / "records.csv"), read(base / "notes.csv")
        out, total = [], 0
        for r in records:
            mine = [n for n in notes if n["record_id"] == r["record_id"] and n["how_seen"] != "depth_location"]
            combos = n_combinations(r, mine)
            total += combos
            for n in mine:
                out.append({"paper_id": r["paper_id"], "record_id": r["record_id"], "record_kind": r["record_kind"],
                            "diagnosis_as_written": r["diagnosis_as_written"], "class": r["class"],
                            "rule_min_count": r["rule_min_count"], "n_combinations": combos,
                            "feature_as_written": n["feature_as_written"], "value": n["occurrence"],
                            "firmness": n["firmness"], "k": n["k"], "n": n["n"], "percent": n["percent"],
                            "how_seen": n["how_seen"], "note_id": n["note_id"]})
        with open(base / "vectors.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=OUT_COLS)
            w.writeheader()
            w.writerows(out)
        print(f"{folder.name}: {len(records)} records, {len(out)} rows; they stand for {total:,} full vectors")


if __name__ == "__main__":
    main()
