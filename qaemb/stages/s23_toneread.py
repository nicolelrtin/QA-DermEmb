"""S23 Toneread: Sonnet's reading of skin tone on the training and validation images of the 10,000-image set.

Sonnet answered the eight skin tone questions (Q4_skintone8: Monk Skin Tone 1-3, 4-7, 8-10; Fitzpatrick type I-II,
III-IV, V-VI; yellow undertone; lighting altering the apparent tone) for every training and validation image
(toneread.embeds). The answers enter no model. The stage asks three things of them:

  A agreement   on the images with a recorded Fitzpatrick type (ISIC metadata, about one image in eleven): does the
                reading follow the recorded type? Share read as each band per recorded type, and the rank correlation
                of the recorded type with P(V-VI) minus P(I-II), over all images and within each kind of image.
  B readings    on all images: how many are read as each band, by split, by kind of image and by subtype, and how the
                Fitzpatrick and the Monk questions agree with each other.
  C dark end    the images read as type V-VI, listed.

An image is "read as" the band whose Fitzpatrick question has the highest P(yes); a question is affirmed at
P(yes) >= 0.5. The test split is not read (the stage stops if a test image reaches it). No model is scored here.

Outputs: reading_by_recorded_type.csv, reading_by_split_kind.csv, reading_by_subtype.csv, monk_against_fitzpatrick.csv,
read_as_dark.csv, tone_readings.csv (one row per image), checks.json, summary.md.
"""
import json

import numpy as np
import pandas as pd

from ..config import ROOT
from ..models import skintone as st
from .s6_classify import load_labels

UPSTREAM = ["manifest"]
VERSION = 2
FITZ = st.FITZ
NR = "not recorded"
BANDS = ["I to II", "III to IV", "V to VI"]
KINDS = {"dermoscopic": "dermoscopic", "clinical: close-up": "clinical photograph", "clinical: overview": "clinical photograph",
         "TBP tile: close-up": "total body photography tile"}
KIND_ORDER = ["dermoscopic", "clinical photograph", "total body photography tile"]


def key(cfg, ctx) -> dict:
    t = cfg.toneread
    done = lambda h: (ROOT / cfg.paths.out_root / "embed" / str(h) / "_DONE").exists()
    return {"toneread": t, "done": {str(h): done(h) for h in list(t.embeds.training) + list(t.embeds.validation)}}


def run(cfg, out, inputs, ctx) -> dict:
    with pd.option_context("future.infer_string", False):
        return _run(cfg, out, inputs, ctx)


def _answers(O, hashes, split):
    P, qs = [], None
    for h in hashes:
        d = O / "embed" / str(h)
        if not (d / "_DONE").exists():
            raise SystemExit(f"the skin tone questions are not answered yet: embed {h}")
        qs = pd.read_parquet(d / "questions.parquet")
        a = pd.read_parquet(d / "answers.parquet", columns=["image_id", "question_id", "original", "p_yes"])
        P.append(a[a.original.astype(int) == 1].pivot(index="image_id", columns="question_id", values="p_yes")[list(qs.question_id)])
    P = pd.concat(P)
    return P.assign(split=split), qs


def _run(cfg, out, inputs, ctx) -> dict:
    t = cfg.toneread
    O = ROOT / cfg.paths.out_root
    Ptr, qs = _answers(O, t.embeds.training, "training")
    Pv, _ = _answers(O, t.embeds.validation, "validation")
    d = pd.concat([Ptr, Pv])
    qid = list(qs.question_id)
    qtext = dict(zip(qs.question_id, qs.question))
    if d.index.duplicated().any() or d[qid].isna().any().any():
        raise SystemExit("an image is answered twice or a skin tone answer is missing")

    src = pd.read_csv(ROOT / cfg.data.root / cfg.data.manifest, dtype=str, keep_default_na=False).set_index("isic_id")
    if (src.split.reindex(d.index) == "test").any() or src.split.reindex(d.index).isna().any():
        raise SystemExit("a test image, or an image outside the set, reached the skin tone reading stage")
    if not ((src.split.reindex(Ptr.index) == "train").all() and (src.split.reindex(Pv.index) == "val").all()):
        raise SystemExit("the embeds listed in toneread.embeds do not hold the splits they are listed under")
    meta = pd.read_csv(ROOT / cfg.explore.metadata, dtype=str, keep_default_na=False).set_index("isic_id")
    d["recorded"] = meta.fitzpatrick_skin_type.reindex(d.index).replace("", NR).fillna(NR).values
    d["kind"] = meta.image_type.reindex(d.index).map(KINDS).fillna("other").values
    lab = load_labels(cfg, pd.DataFrame({"image_id": list(d.index), "patient_id": ""})).set_index("image_id")
    d["subtype"] = lab.c10.reindex(d.index).values
    d["benign_or_malignant"] = lab.c3.reindex(d.index).values

    fq, mq = [str(q) for q in t.fitzpatrick], [str(q) for q in t.monk]
    d["read_as"] = np.array(BANDS)[d[fq].values.argmax(1)]
    d["lean_dark"] = d[fq[2]] - d[fq[0]]
    Y = d[qid] >= 0.5
    kinds = [k for k in KIND_ORDER if (d.kind == k).any()] + (["other"] if (d.kind == "other").any() else [])
    share = lambda m, b: float((d.read_as[m] == b).mean()) if m.sum() else None

    # ---------------- A: the reading against the recorded type
    rows = []
    types = [f for f in FITZ if (d.recorded == f).any()] + [NR]
    for k in ["every kind"] + kinds:
        mk = np.ones(len(d), bool) if k == "every kind" else (d.kind == k).values
        for f in types:
            m = mk & (d.recorded == f).values
            rows.append({"kind_of_image": k, "recorded_type": f, "n": int(m.sum())} | {f"read_as_{b}": share(m, b) for b in BANDS}
                        | {f"affirmed_{q}": (float(Y[q][m].mean()) if m.sum() else None) for q in qid})
    pd.DataFrame(rows).to_csv(out / "reading_by_recorded_type.csv", index=False)
    rec = (d.recorded != NR).values
    num = d.recorded.map({f: i + 1 for i, f in enumerate(FITZ)}).values.astype(float)
    rho = {"every kind": {"n": int(rec.sum()), "rho": st.spearman(num[rec], d.lean_dark.values[rec])}}
    for k in kinds:
        m = rec & (d.kind == k).values
        rho[k] = {"n": int(m.sum()), "rho": st.spearman(num[m], d.lean_dark.values[m])}

    # ---------------- B: the readings on all images
    rows = []
    for sp in ["training", "validation", "both"]:
        ms = np.ones(len(d), bool) if sp == "both" else (d.split == sp).values
        for k in ["every kind"] + kinds:
            m = ms & (np.ones(len(d), bool) if k == "every kind" else (d.kind == k).values)
            rows.append({"split": sp, "kind_of_image": k, "n": int(m.sum())} | {f"n_read_as_{b}": int((d.read_as[m] == b).sum()) for b in BANDS}
                        | {f"read_as_{b}": share(m, b) for b in BANDS} | {f"affirmed_{q}": (float(Y[q][m].mean()) if m.sum() else None) for q in qid})
    by_kind = pd.DataFrame(rows)
    by_kind.to_csv(out / "reading_by_split_kind.csv", index=False)
    rows = []
    for sp in ["training", "validation"]:
        for s_ in sorted(set(d.subtype)):
            m = ((d.split == sp) & (d.subtype == s_)).values
            rows.append({"split": sp, "subtype": s_, "n": int(m.sum())} | {f"n_read_as_{b}": int((d.read_as[m] == b).sum()) for b in BANDS}
                        | {f"read_as_{b}": share(m, b) for b in BANDS})
    pd.DataFrame(rows).to_csv(out / "reading_by_subtype.csv", index=False)
    monk = np.array(["Monk 1 to 3", "Monk 4 to 7", "Monk 8 to 10"])[d[mq].values.argmax(1)]
    cross = pd.crosstab(pd.Series(monk, name="monk_reading"), pd.Series(d.read_as.values, name="fitzpatrick_reading")).reindex(columns=BANDS, fill_value=0)
    cross.to_csv(out / "monk_against_fitzpatrick.csv")
    consistent = float(np.mean([m_.split()[1] == {"I to II": "1", "III to IV": "4", "V to VI": "8"}[b] for m_, b in zip(monk, d.read_as)]))

    # ---------------- C: the dark end
    dark = d[d.read_as == BANDS[2]]
    dark.reset_index()[["image_id", "split", "kind", "recorded", "subtype", "benign_or_malignant"] + qid].to_csv(out / "read_as_dark.csv", index=False)
    d.reset_index()[["image_id", "split", "kind", "recorded", "subtype", "read_as", "lean_dark"] + qid].to_csv(out / "tone_readings.csv", index=False)

    n_yes = Y[fq].sum(axis=1)
    checks = {"n_images": int(len(d)), "n_training": int((d.split == "training").sum()), "n_validation": int((d.split == "validation").sum()),
              "n_recorded_type": int(rec.sum()), "recorded_types": {f: int((d.recorded == f).sum()) for f in types},
              "threshold": 0.5, "questions": qtext, "rank_correlation_recorded_type": rho,
              "reference_stress_test_rho": t.get("stress_rho"),
              "fitzpatrick_questions_affirmed": {str(k): int(v) for k, v in n_yes.value_counts().sort_index().items()},
              "monk_and_fitzpatrick_same_band": consistent,
              "read_as": {b: int((d.read_as == b).sum()) for b in BANDS},
              "read_as_dark": {"n": int(len(dark)), "validation": int((dark.split == "validation").sum()), "with_recorded_type": int((dark.recorded != NR).sum()),
                               "kinds": {k: int(v) for k, v in dark.kind.value_counts().items()},
                               "malignant": int((dark.benign_or_malignant == "malignant").sum())},
              "test_split_read": False}
    (out / "checks.json").write_text(json.dumps(checks, indent=2))
    (out / "summary.md").write_text(_summary(checks, pd.read_csv(out / "reading_by_recorded_type.csv"), by_kind, qid, qtext), encoding="utf-8")
    r = rho["every kind"]["rho"]
    return {"n_images": len(d), "rho_recorded_type": round(r, 3), "n_read_as_dark": len(dark),
            "key_metric": f"skin tone reading: rank correlation with the recorded type {r:.2f} on {int(rec.sum())} images; {len(dark)} of {len(d)} images read as type V to VI"}


def _summary(ch, rt, bk, qid, qtext) -> str:
    pc = lambda v: "n/a" if v is None or pd.isna(v) else f"{100 * v:.0f}%"
    L = ["# Sonnet's reading of skin tone on the training and validation images", "",
         f"{ch['n_images']} images ({ch['n_training']} training, {ch['n_validation']} validation), eight skin tone questions each; "
         f"{ch['n_recorded_type']} have a recorded Fitzpatrick type. An image is read as the band whose Fitzpatrick question has the highest P(yes).", "",
         "## Against the recorded type", "",
         "Rank correlation of the recorded type with P(V to VI) minus P(I to II) (1 = the reading orders the images as the record does, 0 = no relation): "
         + "; ".join(f"{k} {v['rho']:.2f} (n {v['n']})" for k, v in ch["rank_correlation_recorded_type"].items() if v["n"] >= 3) + ".", "",
         "| Kind of image | Recorded type | n | Read as I to II | III to IV | V to VI |", "|---|---|---|---|---|---|"]
    for r in rt.itertuples(index=False):
        if r.n:
            L.append(f"| {r.kind_of_image} | {r.recorded_type} | {r.n} | {pc(r[3])} | {pc(r[4])} | {pc(r[5])} |")
    L += ["", "## All images, by split and kind of image", "", "| Split | Kind of image | n | Read as I to II | III to IV | V to VI (count) |", "|---|---|---|---|---|---|"]
    for r in bk.itertuples(index=False):
        L.append(f"| {r.split} | {r.kind_of_image} | {r.n} | {pc(r[6])} | {pc(r[7])} | {pc(r[8])} ({r[5]}) |")
    L += ["", f"The Monk and the Fitzpatrick questions name the same band on {pc(ch['monk_and_fitzpatrick_same_band'])} of images.", "",
          "## Files", "", "reading_by_recorded_type.csv; reading_by_split_kind.csv; reading_by_subtype.csv; monk_against_fitzpatrick.csv; read_as_dark.csv; tone_readings.csv; checks.json."]
    return "\n".join(L) + "\n"
