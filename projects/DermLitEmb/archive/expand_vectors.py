"""ARCHIVED 2026-12-09 (skill v5): expansion is deferred to the formalized downstream project.
Kept as a reference only; reads the v4 layout and ignores alternative_group.

Generate full feature vectors from the compact vector tables, all of them or a sample.

Run from this folder:
    ../../.venv/bin/python expand_vectors.py                       # sample, 20 draws per record
    ../../.venv/bin/python expand_vectors.py --per-record 200      # a larger sample
    ../../.venv/bin/python expand_vectors.py --fraction 0.05       # draws = 5% of each record's combinations
    ../../.venv/bin/python expand_vectors.py --mode full           # every combination

Reads   vectors.csv in annotations/<paper>/v4/ (written by build_vectors.py)
Writes  expanded/<paper id>.csv   (ignored by git; regenerate at will, the seed makes it repeatable)
        one row per (vector, feature); the feature's value is present or absent

How a vector is drawn. Each feature of a record is given a chance of being present:

    a lesion count is given (k of n, or a percent)    k / n
    present, stated                                   1
    present, hedged ("often", "may")                  P_HEDGED_PRESENT
    optional, no count                                P_OPTIONAL
    absent, hedged ("rarely", "lacks most of")        P_HEDGED_ABSENT
    absent, stated                                    0
    counted by a diagnostic rule                      P_COUNTED each, and the draw is repeated
                                                      until at least rule_min_count are present

A feature that the paper says is present or optional, and that is not drawn, is left out of
the vector (unstated), not written as absent. A feature the paper says is absent is written
as absent unless it is drawn present. These chances are working values chosen by Claude on
2026-12-08, not taken from any paper; change them below.

Sample mode draws --per-record vectors for each record and writes each distinct one once,
with weight = its share of the draws, so a record's weights add up to 1 and a record with
no free feature gives one vector of weight 1. A draw that leaves no feature at all is drawn again.

Full mode writes every combination of the optional (or counted) features, with weight = the
chance of that combination under the table above. Hedged features do not vary in full mode:
they keep the value the paper gives. A record above --max-per-record is skipped and listed.
"""
import argparse
import csv
import random
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil

from versions import HERE, current, papers

P_HEDGED_PRESENT = 0.75
P_OPTIONAL = 0.5
P_HEDGED_ABSENT = 0.25
P_COUNTED = 0.5

OUT_COLS = ["paper_id", "record_id", "vector_id", "weight", "record_kind", "diagnosis_as_written", "class",
            "feature_as_written", "value", "firmness", "how_seen", "note_id"]


MAX_REDRAWS = 1000  # a record whose features can never satisfy the draw is skipped, not looped on


def chance(row):
    """Chance that this feature is present in a lesion of the record."""
    if row["k"] and row["n"] and float(row["n"]) > 0:
        return float(row["k"]) / float(row["n"])
    if row["percent"]:
        return float(row["percent"].strip().rstrip("%")) / 100
    if row["value"] == "present":
        return 1.0 if row["firmness"] == "stated" else P_HEDGED_PRESENT
    if row["value"] == "absent":
        return 0.0 if row["firmness"] == "stated" else P_HEDGED_ABSENT
    return P_COUNTED if row["value"] == "counted" else P_OPTIONAL


def vector(rows, present_ids):
    """The features of one vector: (row, value) pairs. Unstated features are left out."""
    out = []
    for r in rows:
        if r["note_id"] in present_ids:
            out.append((r, "present"))
        elif r["value"] == "absent":
            out.append((r, "absent"))
    return out


def sample(rows, draws, rng):
    kmin = int(rows[0]["rule_min_count"] or 0)
    counted = {r["note_id"] for r in rows if r["value"] == "counted"}
    seen = Counter()
    for _ in range(draws):
        for _attempt in range(MAX_REDRAWS):
            present = frozenset(r["note_id"] for r in rows if rng.random() < chance(r))
            if len(present & counted) >= min(kmin, len(counted)) and vector(rows, present):
                break                                   # a draw with no feature at all is drawn again
        else:
            continue                                    # no acceptable draw; skip rather than loop forever
        seen[present] += 1
    total = sum(seen.values()) or 1
    return [(present, count / total) for present, count in seen.most_common()]


def full(rows):
    kmin = int(rows[0]["rule_min_count"] or 0)
    free = [r for r in rows if r["value"] in ("optional", "counted")]
    fixed = {r["note_id"] for r in rows if r["value"] == "present"}
    out = []
    for size in range(kmin if any(r["value"] == "counted" for r in free) else 0, len(free) + 1):
        for chosen in combinations(free, size):
            ids = {r["note_id"] for r in chosen}
            w = 1.0
            for r in free:
                w *= chance(r) if r["note_id"] in ids else 1 - chance(r)
            if vector(rows, fixed | ids):               # a combination with no feature at all is not a vector
                out.append((frozenset(fixed | ids), w))
    total = sum(w for _, w in out) or 1.0
    return [(present, w / total) for present, w in out]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--mode", choices=["sample", "full"], default="sample")
    ap.add_argument("--per-record", type=int, default=20, help="sample mode: draws per record (default 20)")
    ap.add_argument("--fraction", type=float, default=0.0,
                    help="sample mode: draws = this share of the record's combinations, in place of --per-record")
    ap.add_argument("--max-per-record", type=int, default=10000,
                    help="largest number of vectors, or of draws, for one record (default 10000)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--version", default="", help="folder to read (default: v4)")
    ap.add_argument("papers", nargs="*")
    args = ap.parse_args()
    out_dir = HERE / "expanded"
    out_dir.mkdir(exist_ok=True)
    for folder in papers(args.papers):
        base = current(folder, args.version)
        if base is None or not (base / "vectors.csv").exists():
            continue
        by_record = defaultdict(list)
        with open(base / "vectors.csv", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                by_record[row["record_id"]].append(row)
        rng = random.Random(f"{args.seed}:{folder.name}")
        out, n_vec, skipped = [], 0, []
        for rid, rows in by_record.items():
            combos = int(rows[0]["n_combinations"])
            if args.mode == "full":
                if combos > args.max_per_record:
                    skipped.append((rid, rows[0]["diagnosis_as_written"], combos))
                    continue
                vectors = full(rows)
            else:
                draws = ceil(args.fraction * combos) if args.fraction else args.per_record
                vectors = sample(rows, max(1, min(draws, args.max_per_record)), rng)
            for i, (present, weight) in enumerate(vectors, 1):
                for r, value in vector(rows, present):
                    out.append({"paper_id": r["paper_id"], "record_id": rid, "vector_id": f"{rid}.{i}",
                                "weight": f"{weight:.6g}", "record_kind": r["record_kind"],
                                "diagnosis_as_written": r["diagnosis_as_written"], "class": r["class"],
                                "feature_as_written": r["feature_as_written"], "value": value,
                                "firmness": r["firmness"], "how_seen": r["how_seen"], "note_id": r["note_id"]})
            n_vec += len(vectors)
        with open(out_dir / f"{folder.name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=OUT_COLS)
            w.writeheader()
            w.writerows(out)
        print(f"{folder.name}: {n_vec:,} vectors from {len(by_record) - len(skipped)} records ({args.mode})")
        for rid, dx, combos in skipped:
            print(f"   - skipped {rid} ({dx}): {combos:,} combinations, above --max-per-record; use sample mode")


if __name__ == "__main__":
    main()
