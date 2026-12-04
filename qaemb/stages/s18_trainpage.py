"""S18 Trainpage: the versioned page on the training images of the lab's 10,000-image ISIC set.

The first narrative page (S9, project_narrative/index.html) reports the 1,000 beta images and 500 questions. This stage
writes a second page for one answering model's answers to the 120 lasso-chosen questions on the 7,000 training images.
It only assembles what earlier stages computed, plus a few readings of S10's out-of-fold predictions:

  answers        distribution of the stated P(yes) and confidence, how often each question is affirmed (overall and
                 per subtype), the direct question by group
  clusters       S17 dxclusters' page data unchanged (clusters at every |rho| cut, one-versus-rest AUROC, summed ridge
                 weight, yes rates and overlap, the rare-yes list, the grid of thresholds, the checks), S15's summary
                 of tiers, and thumbnails of each cluster's example images
  ten subtypes   S10's nested cross-validation: balanced accuracy and macro-F1 over the 25 outer folds, the trimmed
                 question sets, and from the out-of-fold predictions the per-subtype sensitivity, precision and
                 one-versus-rest AUROC, the confusion matrix and top-k accuracy (S11's routine)
  importance     the ten-subtype final model's standardised coefficients (all training images; not a score)
  two classes    secondary: ROC of the benign-against-malignant model, of the ten-subtype model read as benign against
                 malignant (S11's collapse) and of the direct question; naevus against melanoma read from the
                 ten-subtype model
  answerers      the same ridge design on other answering models' answers to the same images (trainpage.compare lists
                 their S10 output folders): fold scores, and fold-by-fold differences from this run

Nothing here reads a validation or test image, and no model is scored on the images it was fitted on: the final model
contributes coefficients only. Chapters of the first page that need stages not run on these images (the six classifier
families, SkinGPT-R1's embeddings, the choice of P(malignant) cutoff, worked cases, wording and principal components)
are listed on the page as not rebuilt.

Outputs: page.html (self-contained; copied to project_narrative/ under a versioned name), tenclass_per_subtype.csv,
tenclass_confusion.csv, answerers_compared.csv, payload_check.json, summary.md.
"""
import json
import re
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import ROOT, file_hash
from ..models import trainpage as tp
from .s6_classify import GROUPS, load_labels
from .s9_explore import FONTS, NARRATIVE, _clean, _json_default, font_css, roc_points, thumbnails
from .s11_subtypes import auc, collapse_malignant, tenclass

UPSTREAM = ["manifest", "embed", "ridge", "qclusters", "dxclusters"]
VERSION = 1
TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "train_narrative.html"


def key(cfg, ctx) -> dict:
    t = cfg.trainpage
    return {"trainpage": t, "labels_sha": file_hash(ROOT / cfg.data.root / cfg.data.manifest), "metadata_sha": file_hash(ROOT / cfg.explore.metadata),
            "template": file_hash(TEMPLATE), "base_css": file_hash(NARRATIVE), "sens_target": cfg.classify.sens_target,
            "pair": list(cfg.subtypes.pair), "fonts": {f: file_hash(TEMPLATE.parent / "fonts" / f) for _, _, f in FONTS},
            "compare_done": {c.ridge: (ROOT / cfg.paths.out_root / "ridge" / c.ridge / "_DONE").exists() for c in t.compare}}


def base_css() -> str:
    """The style sheet of the first narrative page, so that both pages keep one look."""
    return re.search(r"<style>(.*?)</style>", NARRATIVE.read_text(encoding="utf-8"), re.S).group(1).replace("/*__FONTS__*/", "")


def run(cfg, out, inputs, ctx) -> dict:
    with pd.option_context("future.infer_string", False):
        return _run(cfg, out, inputs, ctx)


def _run(cfg, out, inputs, ctx) -> dict:
    t = cfg.trainpage
    man = pd.read_parquet(inputs["manifest"] / "manifest.parquet")
    if "split" in man and set(man.split) != {"train"}:
        raise SystemExit(f"trainpage reads training images only; the manifest holds {sorted(set(man.split))}")
    lab = load_labels(cfg, man)
    ids = list(lab.image_id)
    N = len(ids)
    meta = pd.read_csv(ROOT / cfg.explore.metadata, dtype={"patient_id": str, "lesion_id": str}).set_index("isic_id").reindex(ids)
    derm = pd.Series(meta.image_type.eq("dermoscopic").values, index=ids)
    dxp = json.loads((inputs["dxclusters"] / "payload.json").read_text())
    s15 = json.loads((inputs["qclusters"] / "payload.json").read_text())
    classes = dxp["meta"]["subtypes"]
    K = len(classes)
    grp3 = dict(zip(classes, dxp["meta"]["groups3"]))
    y = np.array([classes.index(v) for v in lab.c10.values])
    qids = dxp["questions"]["id"]

    # ---------------- answers
    a = pd.read_parquet(inputs["embed"] / "answers.parquet", columns=["image_id", "question_id", "original", "p_yes", "confidence", "Directional_Score"])
    a = a[a.original.astype(int) == 1]
    P = a.pivot(index="image_id", columns="question_id", values="p_yes").loc[ids]
    C = a.pivot(index="image_id", columns="question_id", values="confidence").loc[ids]
    Pq, Cq = P[qids].values, C[qids].values
    Bq = Pq >= 0.5
    ctrl = P["DQC01"].values if "DQC01" in P else None
    g3 = lab.c3.values
    ans = {"n_answers": int(Pq.size), "yes_share": float(Bq.mean()), "p_hist": tp.value_hist(Pq.ravel()), "conf_hist": tp.value_hist(Cq.ravel()),
           "yes_by_subtype": np.round(np.vstack([Bq[y == k].mean(0) for k in range(K)]).T, 4).tolist(),
           "yes_per_image": {"mean": float(Bq.sum(1).mean()), "by_subtype": [float(Bq[y == k].sum(1).mean()) for k in range(K)]},
           "never_yes": int((Bq.sum(0) == 0).sum()), "under_5pct": int((Bq.mean(0) < 0.05).sum()), "over_50pct": int((Bq.mean(0) > 0.5).sum()),
           "mean_conf": float(Cq.mean()), "topics": int(pd.Series(dxp["questions"]["topic"]).nunique())}
    if ctrl is not None:
        ans["direct"] = {"hist": {g: tp.value_hist(ctrl[g3 == g]) for g in GROUPS}, "n": {g: int((g3 == g).sum()) for g in GROUPS},
                         "yes_share": {g: float((ctrl[g3 == g] >= 0.5).mean()) for g in GROUPS}}

    # ---------------- ten subtypes (S10 out-of-fold predictions)
    oof = pd.read_parquet(inputs["ridge"] / "oof_predictions.parquet")
    melc = meta.melanocytic
    lineage = {c: ("melanocytic" if melc[(lab.c10 == c).values].dropna().astype(str).str.lower().eq("true").mean() > 0.5 else "non-melanocytic") for c in classes}
    per, cm, tsum = tenclass(oof, lab, derm, lineage, classes)
    per.to_csv(out / "tenclass_per_subtype.csv", index=False)
    cm.to_csv(out / "tenclass_confusion.csv")
    summ = pd.read_csv(inputs["ridge"] / "summary.csv")
    sets = []
    for r in summ[(summ.grouping == "patient")].itertuples():
        sets.append({"task": r.task, "set": r.set, "subset": r.subset, "mean": r.fold_mean, "sd": r.fold_sd, "macro_f1": r.macro_f1,
                     "spec95": r.spec_at_sens, "lambda": r.lambda_median})
    me = tp.answerer_row(inputs["ridge"], {"name": str(t.this.name), "mode": str(t.this.mode), "score": str(t.this.score), "ridge": ctx.stage_hashes["ridge"], "this": True})
    ten = {"bacc": me["bacc"], "f1": me["f1"], "bacc_derm": me["bacc_derm"],
           "accuracy": float(tsum.accuracy.mean()), "top2": float(tsum.top2.mean()), "top3": float(tsum.top3.mean()),
           "errors_same_group": float(tsum.errors_same_group.mean()), "errors_same_lineage": float(tsum.errors_same_lineage.mean()),
           "per": [{"subtype": r.subtype, "n": int(r.n), "sens": r.sensitivity, "prec": r.precision, "f1": r.f1, "auroc": r.auroc_ovr,
                    "confused": r.most_confused_with, "confused_share": r.share_to_most_confused} for r in per.set_index("subtype").loc[classes].reset_index().itertuples()],
           "cm": np.round(cm.loc[classes, classes].values, 1).tolist(), "n_derm": int(derm.sum())}

    # ---------------- two classes (secondary)
    bm = np.isin(g3, ["benign", "malignant"])
    y2 = (g3[bm] == "malignant").astype(int)
    o2 = oof[(oof.task == "s1_2c") & (oof.set == "all") & (oof.grouping == "patient")]
    o10 = oof[(oof.task == "flat_10c") & (oof.set == "all") & (oof.grouping == "patient")]
    p2 = tp.mean_over_repeats(o2, ["p::malignant"], ids)[:, 0]
    pm = np.mean([collapse_malignant(g.set_index("image_id").loc[ids, [f"p::{c}" for c in classes]].values, classes, grp3) for _, g in o10.groupby("repeat")], 0)
    neg, pos = cfg.subtypes.pair
    nm = tp.pair_auroc(o10, neg, pos)
    two = {"n_benign": int((y2 == 0).sum()), "n_malignant": int(y2.sum()), "auroc": me["auroc"], "spec95": me["spec95"], "auroc_derm": me["auroc_derm"],
           "direct": me["direct"], "roc": {"two": roc_points(y2, p2[bm]), "ten": roc_points(y2, pm[bm])},
           "collapsed_repeats": [float(v) for v in tsum.collapsed_2c_auroc],
           "nm": {"neg": neg, "pos": pos, "repeats": nm, "n_neg": int((lab.c10 == neg).sum()), "n_pos": int((lab.c10 == pos).sum())}}
    if ctrl is not None:
        two["roc"]["direct"] = roc_points(y2, ctrl[bm])
        direct_summ = summ[(summ.task == "s1_2c") & (summ.set == "control question") & (summ.subset == "all images")]
        two["direct_spec95"] = float(direct_summ.spec_at_sens.iloc[0]) if len(direct_summ) else None

    # ---------------- the answering models compared (their S10 runs on the same images and folds)
    rows = [me]
    for c in t.compare:
        d = ROOT / cfg.paths.out_root / "ridge" / str(c.ridge)
        if not (d / "_DONE").exists():
            raise SystemExit(f"trainpage.compare: no finished S10 output at {d}")
        r = tp.answerer_row(d, {"name": str(c.name), "mode": str(c.mode), "score": str(c.score), "ridge": str(c.ridge), "run": str(c.run), "this": False})
        if r["n_test"] != me["n_test"]:
            raise SystemExit(f"{c.name}: outer folds differ from this run's; the comparison would not be fold by fold")
        r["vs_this"] = {k: tp.paired(r, me, k) for k in ("bacc", "f1", "auroc")}
        rows.append(r)
    pd.DataFrame([{"answering model": r["name"], "how asked": r["mode"], "score used": r["score"], "S10 output": r["ridge"],
                   "balanced accuracy, ten subtypes (mean over 25 folds)": r["bacc"]["mean"], "sd": r["bacc"]["sd"],
                   "macro-F1, ten subtypes": r["f1"]["mean"], "macro-F1 sd": r["f1"]["sd"],
                   "AUROC, benign against malignant": r["auroc"]["mean"], "AUROC sd": r["auroc"]["sd"],
                   "specificity at 95% sensitivity": r["spec95"]["mean"], "AUROC of the direct question": (r["direct"] or {}).get("mean"),
                   "balanced accuracy minus this run's (mean over folds)": r.get("vs_this", {}).get("bacc", {}).get("mean"),
                   "folds in which it is higher than this run": r.get("vs_this", {}).get("bacc", {}).get("higher")} for r in rows]).to_csv(out / "answerers_compared.csv", index=False)

    # ---------------- thumbnails of the clusters' example images
    ex = sorted({i for cut in dxp["cuts"].values() for d in cut["clusters"] for i in d.get("examples", [])})
    paths = man.set_index("image_id").path.reindex(ex)
    th = thumbnails([ROOT / p for p in paths], int(t.thumb_px), int(t.n_jobs))
    pos_of = {i: k for k, i in enumerate(ids)}
    thumbs = {i: {"b": b, "s": int(y[pos_of[i]])} for i, b in zip(ex, th)}

    built = datetime.now().strftime("%Y-%m-%d-%H:%M:%S")
    tiers = [r for r in s15["thresholds"] if r["component"] == s15["meta"]["main"]]
    payload = {
        "meta": {"title": str(t.title), "version": str(t.version), "built": built, "run_id": ctx.run_id, "hashes": dict(ctx.stage_hashes),
                 "experiments": dict(cfg.exp), "n_images": N, "n_questions": len(qids), "subtypes": classes, "groups3": dxp["meta"]["groups3"],
                 "sub_n": dxp["meta"]["sub_n"], "n_derm": int(derm.sum()), "lineage": [lineage[c] for c in classes],
                 "sens_target": float(cfg.classify.sens_target), "old_page": str(t.old_page),
                 "validation": str(t.validation_note)},
        "ans": ans, "cl": dxp, "s15": {"tiers": tiers, "tier_yes": s15["meta"]["tier_yes"], "graded": s15["graded"],
                                       "pairs": [p for p in s15["pairs"] if p["component"] == s15["meta"]["main"] and abs(p["r_min"] - s15["meta"]["r_min"]) < 1e-9]},
        "ten": ten, "sets": sets, "two": two, "cmp": rows, "thumbs": thumbs}
    data = json.dumps(_clean(payload), ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=_json_default).replace("</", "<\\/")
    html = (TEMPLATE.read_text(encoding="utf-8").replace("/*__BASE_CSS__*/", base_css()).replace("/*__FONTS__*/", font_css()).replace("__DATA__", data))
    (out / "page.html").write_text(html, encoding="utf-8")

    # ---------------- the page data against the stage tables
    cl_csv = pd.read_csv(inputs["dxclusters"] / "clusters.csv")
    main_cut = dxp["cuts"][f"{dxp['meta']['r_main']:g}"]
    check = {"clusters_on_page": len(main_cut["clusters"]), "clusters_in_csv": int(len(cl_csv)),
             "shortened_list_in_csv": int(cl_csv.on_shortened_list.sum()),
             "rare_on_page": len(dxp["rare"]), "rare_in_csv": int(len(pd.read_csv(inputs["dxclusters"] / "rare_yes.csv"))),
             "single_on_page": len(main_cut["singles"]), "single_in_csv": int(len(pd.read_csv(inputs["dxclusters"] / "single_questions.csv"))),
             "thumbnails": len(thumbs), "placeholders_left": int(html.count("__DATA__") + html.count("/*__BASE_CSS__*/") + html.count("/*__FONTS__*/")),
             "page_mb": round(len(html.encode("utf-8")) / 1e6, 2)}
    check["consistent"] = bool(check["clusters_on_page"] == check["clusters_in_csv"] and check["rare_on_page"] == check["rare_in_csv"]
                               and check["single_on_page"] == check["single_in_csv"] and check["placeholders_left"] == 0)
    (out / "payload_check.json").write_text(json.dumps(check, indent=2))
    write_summary(out, cfg, payload, check, rows, per, classes)
    return {"n_images": N, "n_questions": len(qids), "balanced_accuracy_10": round(ten["bacc"]["mean"], 3), "macro_f1_10": round(ten["f1"]["mean"], 3),
            "auroc_2c": round(two["auroc"]["mean"], 3), "page_mb": check["page_mb"], "page_consistent": check["consistent"],
            "key_metric": f"ten subtypes bal. acc. {ten['bacc']['mean']:.3f}, macro-F1 {ten['f1']['mean']:.3f} (train CV); "
                          f"{check['clusters_on_page']} clusters, {check['shortened_list_in_csv']} on the shortened list"}


def write_summary(out, cfg, payload, check, rows, per, classes):
    m, ten, two = payload["meta"], payload["ten"], payload["two"]
    f = lambda v, d=3: "n/a" if v is None else f"{v:.{d}f}"
    L = [f"# S18 Trainpage: {m['title']} ({m['version']})", "",
         f"Page built {m['built']} from {m['n_images']} training images and {m['n_questions']} questions: [page.html](page.html) ({check['page_mb']} MB, self-contained). "
         "All scores are cross-validated on the training images (nested, 5 repeats of 5 folds grouped by patient, S10). "
         "The validation images are answered but not scored, and no number from them appears here.", "",
         "## Checks that the page holds what the stages computed", "",
         f"- Clusters at the main cut: {check['clusters_on_page']} on the page, {check['clusters_in_csv']} in S17's clusters.csv.",
         f"- Rarely affirmed questions and clusters: {check['rare_on_page']} on the page, {check['rare_in_csv']} in rare_yes.csv.",
         f"- Questions that join no cluster: {check['single_on_page']} on the page, {check['single_in_csv']} in single_questions.csv.",
         f"- Template placeholders left unfilled: {check['placeholders_left']}. Example thumbnails embedded: {check['thumbnails']}.",
         "- Every answering model in the comparison was scored on the same outer folds (the fold sizes were compared and are equal).", "",
         "## Results shown on the page", "",
         f"Ten subtypes, ridge on the Directional Score: balanced accuracy {f(ten['bacc']['mean'])} (sd over the 25 folds {f(ten['bacc']['sd'])}; chance is 0.100), "
         f"macro-F1 {f(ten['f1']['mean'])}, the true subtype among the first three in {100 * ten['top3']:.0f}% of images.", "",
         "| subtype | images | sensitivity | precision | AUROC against the rest | most often taken for |", "|---|---|---|---|---|---|"]
    for r in ten["per"]:
        L.append(f"| {r['subtype']} | {r['n']} | {f(r['sens'], 2)} | {f(r['prec'], 2)} | {f(r['auroc'])} | {r['confused']} ({100 * r['confused_share']:.0f}%) |")
    L += ["", f"Benign against malignant (secondary; {two['n_benign']} benign and {two['n_malignant']} malignant images): AUROC {f(two['auroc']['mean'])} for the two-class ridge, "
          f"{f(float(np.mean(two['collapsed_repeats'])))} for the ten-subtype model read as benign against malignant, {f((two['direct'] or {}).get('mean'))} for the direct question. "
          f"{two['nm']['neg']} against {two['nm']['pos']}, read from the ten-subtype model: AUROC {f(float(np.mean(two['nm']['repeats'])))}.", "",
          "The answering models on the same images and folds:", "",
          "| answering model | how asked | score | balanced accuracy, ten subtypes | macro-F1 | AUROC, benign against malignant | difference in balanced accuracy from this run (folds higher) |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        v = r.get("vs_this", {}).get("bacc")
        L.append(f"| {r['name']} | {r['mode']} | {r['score']} | {f(r['bacc']['mean'])} ± {f(r['bacc']['sd'])} | {f(r['f1']['mean'])} ± {f(r['f1']['sd'])} | "
                 f"{f(r['auroc']['mean'])} ± {f(r['auroc']['sd'])} | {'this run' if v is None else f'{v['mean']:+.3f} ({v['higher']} of {v['of']})'} |")
    L += ["", "## Files", "", "- page.html; tenclass_per_subtype.csv; tenclass_confusion.csv; answerers_compared.csv; payload_check.json."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
