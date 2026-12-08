"""Expand version 3 records into feature vectors (decision 8 of 2026-12-04).

Run from this folder:  ../../.venv/bin/python build_vectors.py [--max-vectors 32] [paper ids]

Reads   annotations/<paper>/v3/records.csv, notes.csv
Writes  annotations/<paper>/v3/vectors.csv   one row per (vector, feature), with the diagnosis on every row

A record with required features A, B and optional features C, D gives four vectors:
(A,B), (A,B,C), (A,B,D), (A,B,C,D). Absent features are carried in every vector as absent.
A diagnostic rule gives one vector for each set of counted features that satisfies it
(at least rule_min_count of them), with its must-be-absent features absent.

Guard: a record that would give more than --max-vectors vectors is not expanded. It is
written once, with its optional or counted features marked as such, and is listed at the end.
Notes with how_seen = depth_location are left out of the vectors (not morphological).
"""
import argparse
import csv
from itertools import combinations
from math import comb
from pathlib import Path

HERE = Path(__file__).parent
OUT_COLS = ["paper_id", "record_id", "vector_id", "expanded", "record_kind", "diagnosis_as_written", "class",
            "feature_as_written", "value", "firmness", "how_seen", "note_id"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def n_vectors(free, kmin):
    return sum(comb(len(free), j) for j in range(kmin, len(free) + 1))


def expand(record, notes, max_vectors):
    """Return (rows, vector count, expanded?) for one record."""
    notes = [n for n in notes if n["how_seen"] != "depth_location"]
    fixed = [(n, "present") for n in notes if n["occurrence"] == "required"]
    fixed += [(n, "absent") for n in notes if n["occurrence"] == "absent"]
    if record["record_kind"] == "diagnostic_rule":
        free = [n for n in notes if n["occurrence"] == "counted"]
        kmin, free_label = int(record["rule_min_count"] or 0), "counted"
    else:
        free = [n for n in notes if n["occurrence"] == "optional"]
        kmin, free_label = 0, "optional"
    total = n_vectors(free, kmin)

    def row(vid, expanded, n, value):
        return {"paper_id": record["paper_id"], "record_id": record["record_id"], "vector_id": vid,
                "expanded": expanded, "record_kind": record["record_kind"],
                "diagnosis_as_written": record["diagnosis_as_written"], "class": record["class"],
                "feature_as_written": n["feature_as_written"], "value": value, "firmness": n["firmness"],
                "how_seen": n["how_seen"], "note_id": n["note_id"]}

    rows = []
    if total > max_vectors:
        vid = f"{record['record_id']}.all"
        rows += [row(vid, "no", n, v) for n, v in fixed]
        rows += [row(vid, "no", n, free_label) for n in free]
        return rows, total, False
    i = 0
    for size in range(kmin, len(free) + 1):
        for chosen in combinations(free, size):
            i += 1
            vid = f"{record['record_id']}.{i}"
            rows += [row(vid, "yes", n, v) for n, v in fixed]
            rows += [row(vid, "yes", n, "present") for n in chosen]
    return rows, total, True


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--max-vectors", type=int, default=32,
                    help="largest number of vectors one record may give (default 32, that is 5 optional features)")
    ap.add_argument("papers", nargs="*")
    args = ap.parse_args()
    for folder in sorted((HERE / "annotations").iterdir()):
        v3 = folder / "v3"
        if not folder.is_dir() or (args.papers and folder.name not in args.papers) or not (v3 / "notes.csv").exists():
            continue
        records, notes = read(v3 / "records.csv"), read(v3 / "notes.csv")
        out, held, n_vec = [], [], 0
        for r in records:
            rows, total, expanded = expand(r, [n for n in notes if n["record_id"] == r["record_id"]], args.max_vectors)
            out += rows
            if expanded:
                n_vec += total
            else:
                held.append((r, total))
        with open(v3 / "vectors.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=OUT_COLS)
            w.writeheader()
            w.writerows(out)
        print(f"{folder.name}: {len(records)} records, {n_vec} vectors from {len(records) - len(held)} expanded records")
        for r, total in held:
            print(f"   - not expanded: {r['record_id']} ({r['record_kind']}, {r['diagnosis_as_written']}) "
                  f"would give {total} vectors, above the guard of {args.max_vectors}")


if __name__ == "__main__":
    main()
