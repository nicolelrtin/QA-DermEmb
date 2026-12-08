"""Helpers for the Stanford Diverse Dermatology Images (S22 ddi): reading the set's metadata, mapping its disease names
to the ten subtypes, scores with bootstrap intervals over images, and the masking of small counts in what is released
into the repository. Nothing here fits or tunes anything."""
import re

import numpy as np
import pandas as pd

from .skintone import group_scores

TONE_CODES = ("12", "34", "56")


def normalise(name: str) -> str:
    """A disease name as matched by the mapping: lower case, hyphens and underscores as spaces, single spaces."""
    return re.sub(r"\s+", " ", re.sub(r"[-_/]+", " ", str(name).lower())).strip()


def load_mapping(path) -> list[tuple]:
    m = pd.read_csv(path, dtype=str, keep_default_na=False)
    return [(re.compile(r.pattern), r.subtype.strip()) for r in m.itertuples()]


def map_disease(name: str, mapping: list[tuple]) -> str:
    """The subtype of the first pattern found in the name; "" where none matches or the match is marked as outside the ten."""
    n = normalise(name)
    for pat, sub in mapping:
        if pat.search(n):
            return sub
    return ""


def read_metadata(path) -> pd.DataFrame:
    """The set's ddi_metadata.csv as file, skin_tone ("12", "34", "56"), malignant (bool), disease. Column names are
    matched without regard to case; anything unexpected stops with a message that names the columns found."""
    raw = pd.read_csv(path, dtype=str, keep_default_na=False)
    cols = {c.lower().strip(): c for c in raw.columns}
    need = {"file": ("ddi_file", "file", "filename", "image"), "skin_tone": ("skin_tone", "skintone", "fst"),
            "malignant": ("malignant",), "disease": ("disease", "diagnosis")}
    out = {}
    for k, names in need.items():
        hit = next((cols[n] for n in names if n in cols), None)
        if hit is None:
            raise SystemExit(f"{path}: no column for {k} (looked for {names}); columns are {list(raw.columns)}")
        out[k] = raw[hit].str.strip()
    df = pd.DataFrame(out)

    def tone(v):
        try:
            return str(int(float(v)))
        except ValueError:
            return re.sub(r"\D", "", v)

    df["skin_tone"] = df.skin_tone.map(tone)
    bad = sorted(set(df.skin_tone) - set(TONE_CODES))
    if bad:
        raise SystemExit(f"{path}: skin_tone values other than 12, 34, 56: {bad}")
    mal = df.malignant.str.lower().map({"true": True, "1": True, "1.0": True, "false": False, "0": False, "0.0": False})
    if mal.isna().any():
        raise SystemExit(f"{path}: malignant values other than True/False: {sorted(set(df.malignant[mal.isna()]))}")
    df["malignant"] = mal.astype(bool)
    return df


# ------------------------------------------------------------------ scores
METRICS = ("top1", "top3", "sens", "spec", "auroc")
NEEDS = {"top1": "n", "top3": "n", "sens": "n_malignant", "spec": "n_benign", "auroc": "both"}


def boot_group(rows, y, P10, y2, p2, cutoff, n_boot, rng) -> tuple[dict, dict]:
    """Point scores of the images in `rows` and the same on n_boot resamples of those images (drawn with replacement,
    image by image: the set records no patient)."""
    rows = np.asarray(rows)
    f = lambda r: group_scores(y[r], P10[r], y2[r], p2[r], cutoff)
    point = f(rows)
    raw = {k: np.full(n_boot, np.nan) for k in METRICS}
    if len(rows):
        for b in range(n_boot):
            s = f(rows[rng.integers(0, len(rows), len(rows))])
            for k in METRICS:
                raw[k][b] = s[k]
    return point, raw


def scored(rows, y, P10, y2, p2, cutoff, n_boot, rng, min_n, metrics=METRICS) -> tuple[dict, dict]:
    """Counts, and each score with its 95% interval where the count it rests on reaches min_n (None otherwise).
    Also returns the raw bootstrap values of the scores given, for differences between groups."""
    rows = np.asarray(rows)
    n, nm, nb = len(rows), int((y2[rows] == 1).sum()), int((y2[rows] == 0).sum())
    out = {"n": n, "n_malignant": nm, "n_benign": nb}
    enough = {"n": n >= min_n, "n_malignant": nm >= min_n, "n_benign": nb >= min_n, "both": nm >= min_n and nb >= min_n}
    point, raw = boot_group(rows, y, P10, y2, p2, cutoff, n_boot, rng) if any(enough[NEEDS[k]] for k in metrics) else ({}, {})
    kept = {}
    for k in metrics:
        if enough[NEEDS[k]] and np.isfinite(point[k]):
            v = raw[k][np.isfinite(raw[k])]
            out[k] = {"value": float(point[k]), "lo": float(np.quantile(v, 0.025)), "hi": float(np.quantile(v, 0.975))}
            kept[k] = raw[k]
        else:
            out[k] = None
    return out, kept


def difference(a: dict, raw_a: dict, b: dict, raw_b: dict, k: str):
    """Score k of group a minus that of group b with a 95% interval (the groups share no image, so their resamples
    are independent); None where either is not given."""
    if a.get(k) is None or b.get(k) is None:
        return None
    d = raw_a[k] - raw_b[k]
    d = d[np.isfinite(d)]
    return {"value": a[k]["value"] - b[k]["value"], "lo": float(np.quantile(d, 0.025)), "hi": float(np.quantile(d, 0.975))}


# ------------------------------------------------------------------ what may be written into the repository
def mask(n, min_count: int):
    """A count as released: itself, or "<min_count" when it is below it and not zero."""
    n = int(n)
    return n if n == 0 or n >= min_count else f"<{min_count}"


def flat(prefix: str, iv) -> dict:
    """An interval dict as three columns; empty cells where the score is not given."""
    if iv is None:
        return {prefix: None, f"{prefix}_lo": None, f"{prefix}_hi": None}
    return {prefix: round(iv["value"], 4), f"{prefix}_lo": round(iv["lo"], 4), f"{prefix}_hi": round(iv["hi"], 4)}


def pct(iv) -> str:
    return "not given" if iv is None else f"{100 * iv['value']:.0f}% ({100 * iv['lo']:.0f}% to {100 * iv['hi']:.0f}%)"
