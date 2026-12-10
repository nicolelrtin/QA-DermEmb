"""Write each paper's compact vector table: one row per feature of a record, nothing expanded.

Run from this folder:  ../../.venv/bin/python build_vectors.py [--version v5] [paper ids]

Reads   records.csv and notes.csv in annotations/<paper>/v5/
Writes  vectors.csv in the same folder

A record is one sparse vector. Each feature is present, absent, optional (may or may not be
there) or counted (one of the features a diagnostic rule counts). Optional features that share
an alternative_group are mutually exclusive: a lesion shows one of them.

The column n_combinations says how many full vectors the record stands for:
  - each independent optional feature doubles it (there or not);
  - each alternative_group of m features multiplies it by m (when exhaustive, or when k/n is absent),
    or by (m + 1) when k/n counts sum to strictly less than n ("at most one", leaving an implicit none state);
  - a diagnostic rule with counted features multiplies it by the number of sets of counted
    features that reach rule_min_count, sum over j >= rule_min_count of C(counted, j).
For example, ten alternative global patterns of benign naevi stand for 10 vectors, not 2^10.

Nothing is expanded here (decision of 2026-12-08, kept in v5: the stored tables stay compact;
expansion belongs to the formalized downstream project; archive/expand_vectors.py is the old
reference). Notes with how_seen = depth_location are left out (not morphological).
"""
import argparse
import csv
from collections import Counter
from math import comb

from versions import current, papers

OUT_COLS = ["paper_id", "record_id", "record_kind", "diagnosis_as_written", "class", "rule_min_count",
            "n_combinations", "feature_as_written", "value", "alternative_group", "firmness", "k", "n", "percent",
            "how_seen", "note_id"]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def n_combinations(record, notes):
    """How many full vectors a record stands for (see the module docstring)."""
    total = 1
    optional = [n for n in notes if n["occurrence"] == "optional"]
    total *= 2 ** sum(1 for n in optional if not n.get("alternative_group"))
    groups = {}
    for n in optional:
        g = n.get("alternative_group")
        if g:
            groups.setdefault(g, []).append(n)
    for gnotes in groups.values():
        m = len(gnotes)
        if all((x.get("k") or "").isdigit() and (x.get("n") or "").isdigit() for x in gnotes):
            sum_k = sum(int(x["k"]) for x in gnotes)
            n_val = int(gnotes[0]["n"])
            total *= (m + 1) if sum_k < n_val else m
        else:
            total *= m
    if record["record_kind"] == "diagnostic_rule":
        counted = sum(n["occurrence"] == "counted" for n in notes)
        kmin = int(record["rule_min_count"] or 0)
        total *= sum(comb(counted, j) for j in range(kmin, counted + 1))
    return total


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--version", default="", help="folder to work in (default: v5)")
    ap.add_argument("papers", nargs="*")
    args = ap.parse_args()
    for folder in papers(args.papers):
        base = current(folder, args.version)
        if not (base / "notes.csv").exists():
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
                            "alternative_group": n.get("alternative_group", ""),
                            "firmness": n["firmness"], "k": n["k"], "n": n["n"], "percent": n["percent"],
                            "how_seen": n["how_seen"], "note_id": n["note_id"]})
        with open(base / "vectors.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=OUT_COLS)
            w.writeheader()
            w.writerows(out)
        print(f"{folder.name}: {len(records)} records, {len(out)} rows; they stand for {total:,} full vectors")


if __name__ == "__main__":
    main()
