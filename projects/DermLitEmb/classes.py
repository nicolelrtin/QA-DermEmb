"""Look up the class of a diagnosis in skill/lesion-record-annotation/class_map.csv.

Run from this folder:  ../../.venv/bin/python classes.py "Spitz nevi" "pigmented basal cell carcinomas"

The ten classes are the ISIC level-2 labels of data/train_10class_100each/manifest.csv
(label_10c), with the short codes of projects/qa-dermemb-lit (exchange/releases/lit_v0/class_map.csv).
Each row of class_map.csv names a diagnosis and its class; `source` says where the assignment
comes from: isic_metadata (the diagnosis appears under that label in the ISIC metadata in
data/), or assigned (a synonym, an abbreviation, or a diagnosis absent from that metadata,
placed by the label's definition).

The lookup: compare in lower case, without accents or punctuation, with British spellings,
plurals and possessives made standard ("naevi" is "nevus", "Bowen's" is "Bowen"). Anything after
"arising in", "arising from", "associated with" or "in association with" is ignored, so a
melanoma arising in a naevus is a melanoma. Then an exact match wins; otherwise the longest
entry that occurs in the diagnosis as whole words; otherwise OTHER.
"""
import csv
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).parent
CLASS_MAP = HERE / "skill" / "lesion-record-annotation" / "class_map.csv"
KEEP_S = {"scabies", "herpes", "nevus", "molluscum", "situ"}
SPELLING = [("naev", "nev"), ("haem", "hem"), ("tumour", "tumor"), ("oedema", "edema"), ("colour", "color")]


def _singular(w):
    if w in KEEP_S:
        return w
    if w == "nevi":
        return "nevus"
    if w == "lentigines":
        return "lentigo"
    if w.endswith("oses"):
        return w[:-2] + "is"
    if w.endswith("ae") and len(w) > 4:
        return w[:-1]
    if w.endswith("s") and not w.endswith(("ss", "us", "is")) and len(w) > 3:
        return w[:-1]
    return w


def key(diagnosis):
    """The diagnosis in the form used for comparison."""
    s = unicodedata.normalize("NFKD", diagnosis or "").encode("ascii", "ignore").decode().lower()
    s = re.split(r"\b(?:arising (?:in|from)|associated with|in association with)\b", s)[0]
    for a, b in SPELLING:
        s = s.replace(a, b)
    s = re.sub(r"'s\b", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(_singular(w) for w in s.split())


@lru_cache(maxsize=1)
def table():
    with open(CLASS_MAP, newline="", encoding="utf-8") as f:
        return [(key(r["diagnosis"]), r) for r in csv.DictReader(f)]


def codes():
    """The allowed values of the class column."""
    return {r["class"] for _, r in table()}


def lookup(diagnosis):
    """(class, how) for a diagnosis; how is 'exact', 'contains <entry>' or 'no entry'."""
    k = key(diagnosis)
    padded = f" {k} "
    best = None
    for entry, row in table():
        if entry == k:
            return row["class"], "exact"
        if f" {entry} " in padded and (best is None or len(entry) > len(best[0])):
            best = (entry, row)
    if best:
        return best[1]["class"], f"contains '{best[1]['diagnosis']}'"
    return "OTHER", "no entry"


if __name__ == "__main__":
    for d in sys.argv[1:]:
        c, how = lookup(d)
        print(f"{d}\t{c}\t({how})")
