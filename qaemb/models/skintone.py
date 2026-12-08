"""Helpers for S21 skintone: a cursory, traditional estimate of skin tone from the image itself, and scores by group.

The estimate (Nicole's idea of 2026-12-03: sample outside the lesion and remove outliers):

  1. shrink the image so that its long edge is `long_edge` pixels;
  2. take the outer border band (`band_frac` of the short edge on every side), where the lesion usually is not;
  3. mask what is not skin: the black dermoscope vignette and frames, specular highlights and white, saturated ink and
     ruler colours (hues outside red to yellow), and thin dark hair found with a morphological black-hat filter;
  4. draw a random sample of the remaining pixels (fixed seed) and convert it to CIELAB;
  5. remove outliers by the median absolute deviation on L* and b*, on the assumption that lesion and leftover hair are
     a minority of the band;
  6. take the medians and compute the individual typology angle, ITA = arctan((L* - 50) / b*) in degrees.

ITA is a colour measure. Fitzpatrick type is a history of sun reactivity, and dermoscope lighting is not calibrated, so
the two need not agree closely; S21 measures how far they do before the estimate is used for anything.
"""
import base64
import io
import zlib

import numpy as np
from scipy import ndimage as ndi

# the usual six ITA categories (Chardon et al. 1991; Del Bino & Bernerd 2013), lightest first, with their lower bounds
ITA_GROUPS = [("very light", 55.0), ("light", 41.0), ("intermediate", 28.0), ("tan", 10.0), ("brown", -30.0), ("dark", -np.inf)]
FITZ = ["I", "II", "III", "IV", "V", "VI"]


def ita_group(ita: float):
    if ita is None or not np.isfinite(ita):
        return None
    for name, lo in ITA_GROUPS:
        if ita > lo:
            return name
    return ITA_GROUPS[-1][0]


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """sRGB (0..255, any shape ending in 3) to CIELAB under D65."""
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 216 / 24389, np.cbrt(xyz), (24389 / 27 * xyz + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def load_small(path, long_edge: int) -> np.ndarray:
    from PIL import Image

    im = Image.open(path)
    im.draft("RGB", (long_edge * 2, long_edge * 2))
    im = im.convert("RGB")
    w, h = im.size
    s = long_edge / max(w, h)
    if s < 1:
        im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.BILINEAR)
    return np.asarray(im)


def masks(rgb: np.ndarray, p) -> dict:
    """Boolean maps on the shrunken image: the band, and each reason a band pixel is not counted as skin."""
    h, w = rgb.shape[:2]
    b = max(2, int(round(float(p.band_frac) * min(h, w))))
    band = np.ones((h, w), bool)
    band[b:h - b, b:w - b] = False
    lab = rgb_to_lab(rgb)
    L = lab[..., 0]
    r, g, bl = [rgb[..., k].astype(float) / 255 for k in range(3)]
    mx, mn = np.maximum(np.maximum(r, g), bl), np.minimum(np.minimum(r, g), bl)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)
    d = np.maximum(mx - mn, 1e-9)
    hue = np.where(mx == r, ((g - bl) / d) % 6, np.where(mx == g, (bl - r) / d + 2, (r - g) / d + 4)) * 60
    dark = L < float(p.dark_L)
    dark = ndi.binary_dilation(dark, iterations=int(p.dark_grow))            # the soft edge of the vignette
    white = (L > float(p.white_L)) | ((mx > float(p.glare_v)) & (sat < float(p.glare_s)))
    ink = (hue > float(p.ink_hue[0])) & (hue < float(p.ink_hue[1])) & (sat > float(p.ink_s))
    k = int(p.hair_kernel)
    blackhat = ndi.grey_closing(L, size=(k, k)) - L
    hair = ndi.binary_dilation(blackhat > float(p.hair_L), iterations=1)
    return {"band": band, "dark": dark, "white": white, "ink": ink, "hair": hair, "lab": lab}


def estimate(path, image_id: str, p, seed: int, keep_overlay: bool = False) -> dict:
    """The tone estimate of one image; see the module text. Returns the medians, ITA, the shares that say how much of
    the band was usable, and whether the image counts as estimable."""
    try:
        rgb = load_small(path, int(p.long_edge))
    except Exception as e:  # unreadable file
        return {"image_id": image_id, "estimable": False, "why_not": f"unreadable: {type(e).__name__}"}
    m = masks(rgb, p)
    band = m["band"]
    usable = band & ~(m["dark"] | m["white"] | m["ink"] | m["hair"])
    nb, nu = int(band.sum()), int(usable.sum())
    out = {"image_id": image_id, "band_pixels": nb, "usable_share": nu / nb,
           "masked_dark": float((band & m["dark"]).sum() / nb), "masked_white": float((band & m["white"] & ~m["dark"]).sum() / nb),
           "masked_ink": float((band & m["ink"] & ~m["dark"] & ~m["white"]).sum() / nb),
           "masked_hair": float((band & m["hair"] & ~m["dark"] & ~m["white"] & ~m["ink"]).sum() / nb)}
    if nu < int(p.min_pixels) or out["usable_share"] < float(p.min_usable):
        return out | {"estimable": False, "why_not": "too little skin in the band"}
    rng = np.random.default_rng([int(seed), zlib.crc32(str(image_id).encode())])
    yy, xx = np.nonzero(usable)
    pick = rng.choice(nu, size=min(nu, int(p.n_sample)), replace=False)
    yy, xx = yy[pick], xx[pick]
    lab = m["lab"][yy, xx]
    keep = np.ones(len(lab), bool)
    for ch in (0, 2):                                    # L* and b*
        v = lab[:, ch]
        med = np.median(v)
        mad = 1.4826 * np.median(np.abs(v - med))
        keep &= np.abs(v - med) <= float(p.mad_k) * max(mad, 1e-6)
    kept = lab[keep]
    Lm, am, bm = [float(np.median(kept[:, k])) for k in range(3)]
    spread = float(1.4826 * np.median(np.abs(lab[:, 0] - np.median(lab[:, 0]))))
    ita = float(np.degrees(np.arctan2(Lm - 50.0, bm)))
    out |= {"sampled": int(len(lab)), "kept_share": float(keep.mean()), "L": Lm, "a": am, "b": bm, "L_spread": spread, "ita": ita, "ita_group": ita_group(ita)}
    if spread > float(p.max_spread):
        out |= {"estimable": False, "why_not": "the band is too uneven (lesion or shadow fills it)"}
    else:
        out |= {"estimable": True, "why_not": ""}
    if keep_overlay:
        out["overlay"] = overlay(rgb, band, usable, yy[keep], xx[keep])
    return out


def overlay(rgb, band, usable, ky, kx) -> str:
    """The shrunken image with the inner edge of the band drawn, masked band pixels dimmed and kept pixels marked;
    a JPEG as base64."""
    from PIL import Image

    im = rgb.astype(float).copy()
    off = band & ~usable
    im[off] = im[off] * 0.35 + np.array([40, 40, 40]) * 0.65
    edge = band & ~ndi.binary_erosion(band)
    inner = ndi.binary_dilation(~band) & band
    im[inner | edge] = [255, 255, 255]
    im[ky, kx] = [0, 200, 255]
    b = io.BytesIO()
    Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(b, "JPEG", quality=80)
    return base64.b64encode(b.getvalue()).decode()


def spearman(x, y) -> float:
    from scipy.stats import spearmanr

    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 3 or len(set(x[ok])) < 2 or len(set(y[ok])) < 2:
        return float("nan")
    return float(spearmanr(x[ok], y[ok]).statistic)


# ------------------------------------------------------------------ scores of the frozen models within a group of images
def group_scores(y, P10, y2, p2, cutoff: float) -> dict:
    """First-choice and first-three accuracy of the ten-subtype model, and for benign against malignant the sensitivity
    and specificity at a fixed cutoff and the AUROC. y2 is 1 malignant, 0 benign, -1 neither. nan where undefined."""
    from .valscore import auroc

    order = np.argsort(-P10, 1)
    mal, ben = y2 == 1, y2 == 0
    call = p2 >= cutoff
    return {"top1": float((order[:, 0] == y).mean()) if len(y) else np.nan,
            "top3": float((order[:, :3] == y[:, None]).any(1).mean()) if len(y) else np.nan,
            "sens": float(call[mal].mean()) if mal.any() else np.nan,
            "spec": float((~call[ben]).mean()) if ben.any() else np.nan,
            "auroc": auroc(mal[mal | ben], p2[mal | ben]) if mal.any() and ben.any() else np.nan}


# which count has to reach the smallest number for a score to be printed
NEEDS = {"top1": "n", "top3": "n", "sens": "n_malignant", "spec": "n_benign", "auroc": "both"}


def scored_group(rows, y, P10, y2, p2, cutoff, groups, n_boot, rng, min_n) -> dict:
    """Scores of the images in `rows` with patient-bootstrap intervals; a score is given only where its count reaches
    min_n (for the AUROC, both classes), otherwise the count alone."""
    from .valscore import boot_indices, interval

    rows = np.asarray(rows)
    n, nm, nb = len(rows), int((y2[rows] == 1).sum()), int((y2[rows] == 0).sum())
    out = {"n": n, "n_malignant": nm, "n_benign": nb, "n_patients": int(len(set(groups[rows]))) if n else 0}
    enough = {"n": n >= min_n, "n_malignant": nm >= min_n, "n_benign": nb >= min_n, "both": nm >= min_n and nb >= min_n}
    if not any(enough.values()):
        return out | {k: None for k in NEEDS}
    f = lambda r: group_scores(y[r], P10[r], y2[r], p2[r], cutoff)
    point = f(rows)
    idxs = boot_indices(groups[rows], n_boot, rng)
    raw = {k: np.array([f(rows[ix])[k] for ix in idxs]) for k in NEEDS if enough[NEEDS[k]]}
    for k in NEEDS:
        out[k] = interval(raw[k], point[k]) if k in raw and np.isfinite(point[k]) else None
    return out


def share_interval(flag, groups, n_boot, rng) -> dict:
    """A share with its patient-bootstrap interval."""
    from .valscore import boot_indices, interval

    flag = np.asarray(flag, float)
    if not len(flag):
        return {"value": None, "lo": None, "hi": None, "se": None}
    idxs = boot_indices(groups, n_boot, rng)
    return interval([flag[ix].mean() for ix in idxs], float(flag.mean()))


# ------------------------------------------------------------------ which answers moved a decision
def contributions(m: dict, X, cls: str):
    """Per image and question, coefficient x standardised answer score of a frozen final model (its own selection and
    scaling, as fitted on the training images), towards class `cls`. Returns (contributions, intercept, question ids).
    The model's score for `cls` is the intercept plus the row sum; we never show that sum, only the single terms."""
    pipe = m["model"]
    Z = pipe[:-1].transform(X[m["all_question_ids"]].values.astype(float))
    clf, classes = pipe[-1], list(m["classes"])
    if clf.coef_.shape[0] == 1:
        sign = 1.0 if classes.index(cls) == 1 else -1.0
        return Z * (sign * clf.coef_[0]), float(sign * clf.intercept_[0]), list(m["question_ids"])
    k = classes.index(cls)
    return Z * clf.coef_[k], float(clf.intercept_[k]), list(m["question_ids"])


def contrast(C, yes, score, a, b, groups, n_boot, rng) -> list[dict]:
    """For every question: its mean contribution in the images `a` and in the images `b` (index arrays), the
    difference with a patient-bootstrap interval (patients resampled over a and b together), and the share of images
    on which the question is affirmed in each, and the mean answer score in each (the score the model was fitted on:
    for Sonnet the Directional Score, from -1, a confident no, to +1, a confident yes). The score matters because a
    question nobody affirms can still move the decision when the "no" is less confident."""
    from .valscore import boot_indices

    a, b = np.asarray(a), np.asarray(b)
    rows = np.concatenate([a, b])
    isa = np.concatenate([np.ones(len(a), bool), np.zeros(len(b), bool)])
    d = C[a].mean(0) - C[b].mean(0)
    boots = []
    for ix in boot_indices(groups[rows], n_boot, rng):
        ia, ib = rows[ix][isa[ix]], rows[ix][~isa[ix]]
        if len(ia) and len(ib):
            boots.append(C[ia].mean(0) - C[ib].mean(0))
    lo, hi = np.quantile(np.array(boots), [.025, .975], axis=0)
    return [{"q": int(j), "mean_a": float(C[a, j].mean()), "mean_b": float(C[b, j].mean()), "diff": float(d[j]), "lo": float(lo[j]), "hi": float(hi[j]),
             "yes_a": float(yes[a, j].mean()), "yes_b": float(yes[b, j].mean()),
             "score_a": float(score[a, j].mean()), "score_b": float(score[b, j].mean())} for j in range(C.shape[1])]

