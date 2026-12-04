"""Plan item G pilot (2026-11-22): the 121 questions (Q3_lasso120_10c) asked in three ways, each compared with the beta
run's answers to the same questions on the same images (500 questions in 41 topic prompts; embed 6cd6f95ebcbd).
Writes per_arm.csv, per_question.csv and topic_cohesion.csv next to this file.
  .venv/bin/python reports/2026-11-22_pilotG_answer_formats/compare.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).parent
A = ROOT / "outputs/qaemb/answer"
ARMS = {  # name -> (answer hash, run, how asked)
    "topic_r1": ("d12449dde8ca", "20261122-200156_pilotG-topic-r1", "121 questions in their topic prompts (34), verbose format"),
    "topic_r2": ("c5d46af7ff34", "20261122-200757_pilotG-topic-r2", "the same, a second replicate"),
    "all_indep": ("4b5a71f1b23f", "20261122-200757_pilotG-all-indep", "all 121 in one prompt, system prompt to judge each on its own"),
    "stateless": ("eb05954ab710", "20261122-202458_pilotG-stateless", "one question per prompt (20 of the 50 images)"),
}
SPEND = {"topic_r1": 1.47, "topic_r2": 1.55, "all_indep": 1.23, "stateless": 0.92}   # claude_spend.csv by run


def load(h):
    d = pd.read_parquet(A / h / "answers_raw.parquet")
    d = d[d.patch_id == -1][["image_id", "question_id", "p_yes", "confidence"]]
    d["dir"] = (2 * d.p_yes - 1) * d.confidence
    return d


beta = pd.read_csv(ROOT / "outputs/qaemb/embed/6cd6f95ebcbd/answers_readable.csv",
                   usecols=["image_id", "question_id", "topic", "label_raw", "p_yes_original", "confidence_original"])
beta = beta.rename(columns={"p_yes_original": "p_yes", "confidence_original": "confidence"})
beta = beta[beta.patch_id == -1] if "patch_id" in beta else beta
beta["dir"] = (2 * beta.p_yes - 1) * beta.confidence
topic = beta.drop_duplicates("question_id").set_index("question_id").topic
arms = {k: load(h) for k, (h, _, _) in ARMS.items()}
qids = sorted(arms["topic_r1"].question_id.unique())
feat = [q for q in qids if not q.startswith("DQC")]


def pair(a, b, ref="beta"):
    m = a.merge(b, on=["image_id", "question_id"], suffixes=("", "_ref"))
    m = m[~m.question_id.str.startswith("DQC")]
    ya, yb = m.p_yes >= 0.5, m.p_yes_ref >= 0.5
    # per question, correlation across images of the Directional Score (how well the ranking of images is kept)
    rq = m.groupby("question_id").apply(lambda g: g.dir.corr(g.dir_ref, method="spearman") if g.dir.std() > 0 and g.dir_ref.std() > 0 else np.nan)
    return {"reference": ref, "n_images": m.image_id.nunique(), "n_pairs": len(m),
            "verdict_agreement": (ya == yb).mean(), "r_directional": m.dir.corr(m.dir_ref),
            "median_r_per_question": rq.median(), "mean_abs_diff_p_yes": (m.p_yes - m.p_yes_ref).abs().mean(),
            "frac_yes": ya.mean(), "frac_yes_ref": yb.mean(), "mean_conf": m.confidence.mean(), "mean_conf_ref": m.confidence_ref.mean()}, rq


def cohesion(d):
    """Mean Spearman correlation across images of the Directional Score, for question pairs in the same topic and in
    different topics (the within-prompt likeness of FINDINGS 21)."""
    w = d[d.question_id.isin(feat)].pivot(index="image_id", columns="question_id", values="dir")
    w = w.loc[:, w.std() > 0]
    c = w.corr(method="spearman").values
    t = topic.reindex(w.columns).values
    iu = np.triu_indices(len(t), 1)
    same = t[iu[0]] == t[iu[1]]
    v = c[iu]
    return np.nanmean(v[same]), np.nanmean(v[~same])


rows, perq, coh = [], {}, []
for k, d in arms.items():
    r, rq = pair(d, beta)
    rows.append({"arm": k, "how": ARMS[k][2], "run": ARMS[k][1], "complete": len(d) == d.image_id.nunique() * len(qids),
                 "usd": SPEND[k], "usd_per_image": SPEND[k] / d.image_id.nunique(), **r})
    perq[k] = rq
# replicate ceiling, and the stateless arm against the topic replicate on its 20 images
for a, b in [("topic_r2", "topic_r1"), ("all_indep", "topic_r1"), ("stateless", "topic_r1")]:
    r, rq = pair(arms[a], arms[b], ref=b)
    rows.append({"arm": a, "how": ARMS[a][2], "run": ARMS[a][1], **r})
    perq[f"{a}_vs_{b}"] = rq
s20 = set(arms["stateless"].image_id)
for k, d in [("beta_500q", beta[beta.question_id.isin(qids)]), *arms.items()]:
    for sub, dd in [("50", d), ("20", d[d.image_id.isin(s20)])]:
        if k == "stateless" and sub == "50":
            continue
        if dd.image_id.nunique() < 20:
            continue
        s, o = cohesion(dd)
        coh.append({"arm": k, "images": sub, "same_topic": s, "different_topic": o, "gap": s - o})
pd.DataFrame(rows).to_csv(OUT / "per_arm.csv", index=False, float_format="%.4f")
pd.DataFrame(perq).to_csv(OUT / "per_question.csv", float_format="%.4f")
pd.DataFrame(coh).to_csv(OUT / "topic_cohesion.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 250)
print(pd.DataFrame(rows).drop(columns=["how", "run"]).round(3).to_string())
print(pd.DataFrame(coh).round(3).to_string())
