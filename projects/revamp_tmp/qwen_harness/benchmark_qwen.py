"""Benchmark candidate annotations (e.g., qwen_v5) against gold annotations (v5).

Pure Python 3 standard library only.
Normalizes features via database/feature_synonyms.json (falling back to lowercased
verbatim text for unseen features) and evaluates:
  - Record count parity & (record_kind, class) F1
  - Canonical feature Precision / Recall / F1
  - Exact k/n match rate on matched study-group features
  - occurrence / firmness / how_seen agreement on matched canonical features

Run from repo root:
    python3 qwen_harness/benchmark_qwen.py --gold v5 --candidate qwen_v5 [--out qwen_harness/BENCHMARK_REPORT.md]
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SYNONYMS_PATH = HERE / "database" / "feature_synonyms.json"
sys.path.insert(0, str(HERE))

from versions import current, papers as list_papers  # noqa: E402


def load_raw_to_cid():
    if not SYNONYMS_PATH.exists():
        return {}
    data = json.loads(SYNONYMS_PATH.read_text(encoding="utf-8"))
    out = {}
    for cid, meta in data["concepts"].items():
        for raw in meta["raw_features"]:
            out[raw] = cid
    return out


def norm_feat(raw, raw_to_cid):
    s = (raw or "").strip()
    return raw_to_cid.get(s, f"raw::{s.lower()}")


def read_csv(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def multiset_f1(gold_items, cand_items):
    g_cnt = Counter(gold_items)
    c_cnt = Counter(cand_items)
    tp = sum(min(g_cnt[k], c_cnt[k]) for k in g_cnt)
    fp = sum(c_cnt.values()) - tp
    fn = sum(g_cnt.values()) - tp
    p = tp / (tp + fp) if (tp + fp) else (1.0 if not gold_items else 0.0)
    r = tp / (tp + fn) if (tp + fn) else (1.0 if not cand_items else 0.0)
    f1 = (2 * p * r / (p + r)) if (p + r) else 0.0
    return p, r, f1


def evaluate_paper(folder, gold_ver, cand_ver, raw_to_cid):
    g_base = current(folder, gold_ver)
    c_base = current(folder, cand_ver)
    g_recs = read_csv(g_base / "records.csv")
    g_notes = read_csv(g_base / "notes.csv")
    c_recs = read_csv(c_base / "records.csv")
    c_notes = read_csv(c_base / "notes.csv")

    if not g_recs:
        return None
    if not c_recs:
        return {
            "paper_id": folder.name,
            "missing_candidate": True,
            "gold_records": len(g_recs),
            "cand_records": 0,
            "gold_notes": len(g_notes),
            "cand_notes": 0,
            "rec_kind_class_f1": 0.0,
            "feat_precision": 0.0,
            "feat_recall": 0.0,
            "feat_f1": 0.0,
            "kn_exact_match": 0.0,
            "occ_agreement": 0.0,
            "firm_agreement": 0.0,
            "how_seen_agreement": 0.0,
        }

    # Record (kind, class) F1
    g_kc = [(r["record_kind"], r["class"]) for r in g_recs]
    c_kc = [(r["record_kind"], r["class"]) for r in c_recs]
    _, _, kc_f1 = multiset_f1(g_kc, c_kc)

    # Feature multiset keyed by (record_kind, class, canonical_id)
    g_rmap = {r["record_id"]: r for r in g_recs}
    c_rmap = {r["record_id"]: r for r in c_recs}

    def index_notes(notes, rmap):
        keys = []
        by_key = defaultdict(list)
        for n in notes:
            r = rmap.get(n["record_id"])
            if not r:
                continue
            cid = norm_feat(n["feature_as_written"], raw_to_cid)
            key = (r["record_kind"], r["class"], cid)
            keys.append(key)
            by_key[key].append(n)
        return keys, by_key

    g_keys, g_by_k = index_notes(g_notes, g_rmap)
    c_keys, c_by_k = index_notes(c_notes, c_rmap)
    fp, fr, ff1 = multiset_f1(g_keys, c_keys)

    # Compare attributes on matched keys
    occ_hits = firm_hits = hs_hits = attr_total = 0
    kn_hits = kn_total = 0
    for key in set(g_by_k) & set(c_by_k):
        g_list = sorted(g_by_k[key], key=lambda x: (x["occurrence"], x["k"], x["n"], x["how_seen"]))
        c_list = sorted(c_by_k[key], key=lambda x: (x["occurrence"], x["k"], x["n"], x["how_seen"]))
        for gn, cn in zip(g_list, c_list):
            attr_total += 1
            if gn["occurrence"] == cn["occurrence"]:
                occ_hits += 1
            if gn["firmness"] == cn["firmness"]:
                firm_hits += 1
            if gn["how_seen"] == cn["how_seen"]:
                hs_hits += 1
            if gn["k"] or gn["n"]:
                kn_total += 1
                if gn["k"] == cn["k"] and gn["n"] == cn["n"]:
                    kn_hits += 1

    return {
        "paper_id": folder.name,
        "missing_candidate": False,
        "gold_records": len(g_recs),
        "cand_records": len(c_recs),
        "gold_notes": len(g_notes),
        "cand_notes": len(c_notes),
        "rec_kind_class_f1": round(kc_f1, 4),
        "feat_precision": round(fp, 4),
        "feat_recall": round(fr, 4),
        "feat_f1": round(ff1, 4),
        "kn_exact_match": round(kn_hits / kn_total, 4) if kn_total else None,
        "occ_agreement": round(occ_hits / attr_total, 4) if attr_total else 0.0,
        "firm_agreement": round(firm_hits / attr_total, 4) if attr_total else 0.0,
        "how_seen_agreement": round(hs_hits / attr_total, 4) if attr_total else 0.0,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gold", default="v5", help="Gold annotation folder (default: v5)")
    ap.add_argument("--candidate", default="qwen_v5", help="Candidate annotation folder (default: qwen_v5)")
    ap.add_argument("--out", default="", help="Optional markdown report path")
    ap.add_argument("papers", nargs="*", help="Paper IDs (default: all)")
    args = ap.parse_args()

    raw_to_cid = load_raw_to_cid()
    rows = []
    for folder in list_papers(args.papers):
        res = evaluate_paper(folder, args.gold, args.candidate, raw_to_cid)
        if res is not None:
            rows.append(res)

    if not rows:
        sys.exit("No gold papers found.")

    def mean(field):
        vals = [r[field] for r in rows if r[field] is not None]
        return round(sum(vals) / len(vals), 4) if vals else None

    macro = {
        "rec_kind_class_f1": mean("rec_kind_class_f1"),
        "feat_precision": mean("feat_precision"),
        "feat_recall": mean("feat_recall"),
        "feat_f1": mean("feat_f1"),
        "kn_exact_match": mean("kn_exact_match"),
        "occ_agreement": mean("occ_agreement"),
        "firm_agreement": mean("firm_agreement"),
        "how_seen_agreement": mean("how_seen_agreement"),
    }

    md = [
        f"# Benchmark Report: `{args.candidate}` vs Gold `{args.gold}`",
        "",
        "| Paper | Recs (G/C) | Notes (G/C) | Kind+Class F1 | Feat P | Feat R | Feat F1 | k/n Match | Occ Agr | HowSeen Agr |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        kn_str = f"{r['kn_exact_match']:.4f}" if r["kn_exact_match"] is not None else "n/a"
        md.append(
            f"| `{r['paper_id']}` | {r['gold_records']}/{r['cand_records']} | {r['gold_notes']}/{r['cand_notes']} | "
            f"{r['rec_kind_class_f1']:.4f} | {r['feat_precision']:.4f} | {r['feat_recall']:.4f} | {r['feat_f1']:.4f} | "
            f"{kn_str} | {r['occ_agreement']:.4f} | {r['how_seen_agreement']:.4f} |"
        )
    kn_m = f"{macro['kn_exact_match']:.4f}" if macro["kn_exact_match"] is not None else "n/a"
    md.append(
        f"| **Macro Avg** | - | - | **{macro['rec_kind_class_f1']:.4f}** | **{macro['feat_precision']:.4f}** | "
        f"**{macro['feat_recall']:.4f}** | **{macro['feat_f1']:.4f}** | **{kn_m}** | "
        f"**{macro['occ_agreement']:.4f}** | **{macro['how_seen_agreement']:.4f}** |"
    )

    report = "\n".join(md) + "\n"
    if args.out:
        out_p = HERE / args.out
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(report, encoding="utf-8")
        print(f"Wrote benchmark report to {out_p}")
    print(report)
    print("MACRO_JSON:", json.dumps(macro))


if __name__ == "__main__":
    main()
