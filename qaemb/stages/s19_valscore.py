"""S19 Valscore: the frozen models and cluster definitions scored once on the validation images.

Until 2026-12-03 the validation images of the lab's 10,000-image ISIC set were answered but not scored. On that day
Nicole asked for them to be scored and for every reported number to be a validation number. This stage does it in two
steps that are kept apart in the code and in the outputs.

Step 1, freeze. Before any validation label is read, everything that is fixed from the training images is written to
frozen_spec.json and frozen_spec.md:
  final models     S10's ridge models fitted on all training images (lambda by grouped cross-validation on them), for
                   every answering model in valscore.answerers, both tasks and the fewer-question sets; file hashes
  cutoffs          P(malignant) cutoff for 95% sensitivity from S10's out-of-fold predictions on the training images
                   (mean over the repeats), and the same for the direct question from the training answers
  clusters         S17's clusters at every cut: members, directions, the subtype each is named after, the shortened
                   list and its thresholds, the rarely affirmed list with, for each finding, the cluster it occurs with and its subtype
  rules            the smallest count for which an AUROC or a percentage is printed, the bootstrap
Step 2, score. The validation images (valscore.parts: those without and those with a patient in the training split)
are loaded and scored. Nothing is refitted and nothing is chosen on them.
  classifier       ten subtypes (balanced accuracy, macro-F1, top two and three, per subtype, confusion matrix, the
                   fewer-question sets), benign against malignant (AUROC, ROC, sensitivity and specificity at the
                   training cutoff), the ten-subtype model read as benign against malignant, naevus against melanoma,
                   the direct question. On all validation images and on those without a shared patient
  uncertainty      bootstrap over patients (valscore.n_boot resamples; ISIC patient where recorded, else lesion)
  answering models each model's own frozen ridge on its own validation answers; differences from this run's model on
                   the same resamples
  clusters         the training clusters described on the validation answers (dx.describe_groups): AUROC per subtype,
                   yes rates, overlap, share affirmed. A cluster keeps the subtype it was named after on the training
                   images; the validation AUROC shown for it is the one for that subtype. Ridge sums are a property of
                   the trained model and are unchanged. Which of the training shortlist still pass the frozen
                   thresholds; the rarely affirmed list on validation
  answers          the distributions of chapter I on the validation images
  small counts     an AUROC is not given for a subtype with fewer than valscore.min_n validation images, nor a share
                   whose denominator is below it; overlap is measured from members affirmed on at least that many
Checks (reported apart from the results): no validation image or lesion is in the training split; the questions and
their order are the same in the training and validation answers, for every answering model; class counts; scores with
shuffled validation labels; a clustering of the validation answers against the training clustering (adjusted Rand
index, with training subsamples of the same size as the yardstick); training cross-validation beside validation.

Outputs: frozen_spec.json, frozen_spec.md, headline.csv, answerers_validation.csv, tenclass_per_subtype.csv,
tenclass_confusion.csv, question_sets.csv, clusters_validation.csv, shortlist_validation.csv, rare_yes_validation.csv,
cv_against_validation.csv, checks.json, predictions.parquet, payload.json (for the page), summary.md.
"""
import hashlib
import json
from datetime import datetime

import numpy as np
import pandas as pd

from ..config import ROOT, file_hash
from ..models import dxclusters as dx
from ..models import qclusters as qc
from ..models import trainpage as tp
from ..models import valscore as vs
from .s6_classify import GROUPS, SOURCE_NAMES, load_labels
from .s9_explore import roc_points
from .s11_subtypes import collapse_malignant

UPSTREAM = ["manifest", "embed", "ridge", "qclusters", "dxclusters"]
VERSION = 1


def _done(cfg, stage, h):
    return (ROOT / cfg.paths.out_root / stage / str(h) / "_DONE").exists()


def key(cfg, ctx) -> dict:
    v = cfg.valscore
    return {"valscore": v, "seed": cfg.seed, "sens_target": cfg.classify.sens_target, "pair": list(cfg.subtypes.pair),
            "labels_sha": file_hash(ROOT / cfg.data.root / cfg.data.manifest), "metadata_sha": file_hash(ROOT / cfg.explore.metadata),
            "done": {str(h): _done(cfg, "embed", h) for a in v.answerers for h in a.val_embeds}}


def run(cfg, out, inputs, ctx) -> dict:
    with pd.option_context("future.infer_string", False):
        return _run(cfg, out, inputs, ctx)


def _r(v, d=3):
    return None if v is None or not np.isfinite(v) else round(float(v), d)


def _iv(d, nd=4):
    return {k: (None if x is None else round(float(x), nd)) for k, x in d.items()}


def _sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def _run(cfg, out, inputs, ctx) -> dict:
    import joblib

    v = cfg.valscore
    O = ROOT / cfg.paths.out_root
    rng = np.random.default_rng(cfg.seed)
    min_n, sens_t = int(v.min_n), float(cfg.classify.sens_target)

    # ================================================================ step 1: freeze, from the training images only
    man_tr = pd.read_parquet(inputs["manifest"] / "manifest.parquet")
    if "split" in man_tr and set(man_tr.split) != {"train"}:
        raise SystemExit(f"valscore must be run on the training experiments; the manifest holds {sorted(set(man_tr.split))}")
    lab_tr = load_labels(cfg, man_tr)
    ids_tr = list(lab_tr.image_id)
    dxp = json.loads((inputs["dxclusters"] / "payload.json").read_text())
    cm_ = dxp["meta"]
    classes, grp3l = cm_["subtypes"], cm_["groups3"]
    K = len(classes)
    grp3 = dict(zip(classes, grp3l))
    qids = dxp["questions"]["id"]
    Q = len(qids)
    r0 = float(cm_["r_main"])
    dflt = cm_["default"]
    y_tr = np.array([classes.index(c) for c in lab_tr.c10.values])
    meta = pd.read_csv(ROOT / cfg.explore.metadata, dtype={"patient_id": str, "lesion_id": str}).set_index("isic_id")
    melc = meta.melanocytic.reindex(ids_tr)
    lineage = {c: ("melanocytic" if melc[(lab_tr.c10 == c).values].dropna().astype(str).str.lower().eq("true").mean() > 0.5 else "non-melanocytic") for c in classes}

    answerers, frozen_models = [], []
    for a in v.answerers:
        rd = inputs["ridge"] if str(a.ridge) == "this" else O / "ridge" / str(a.ridge)
        if not (rd / "_DONE").exists():
            raise SystemExit(f"valscore.answerers: no finished S10 output at {rd}")
        fm = pd.read_csv(rd / "final_models" / "final_models.csv")
        models = {}
        for r in fm.itertuples():
            f = rd / "final_models" / f"{r.task}_{r.set}.joblib"
            m = joblib.load(f)
            if m["source"] != str(a.source):
                raise SystemExit(f"{a.name}: the final model was fitted on '{m['source']}', the config says '{a.source}'")
            models[(r.task, r.set)] = m
            frozen_models.append({"answering model": str(a.name), "score": SOURCE_NAMES[str(a.source)], "ridge": rd.name, "task": r.task, "set": r.set,
                                  "n_questions": int(r.n_questions), "lambda": float(r._5) if hasattr(r, "_5") else float(fm.loc[r.Index, "lambda"]),
                                  "n_training_images": int(r.n_images), "file_sha256_16": _sha(f),
                                  "file_written": datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d-%H:%M:%S")})
        oof = pd.read_parquet(rd / "oof_predictions.parquet")
        cut = vs.train_cutoff(oof, sens_t)
        cv = tp.answerer_row(rd, {})
        cv["top3"] = vs.train_cv_top3(oof, classes)
        o10 = oof[(oof.task == "flat_10c") & (oof.set == "all") & (oof.grouping == "patient")]
        cv["nm"] = float(np.mean(tp.pair_auroc(o10, *cfg.subtypes.pair)))
        answerers.append({"cfg": a, "ridge_dir": rd, "models": models, "cutoff": cut, "cv": cv, "this": str(a.ridge) == "this"})
    me = next(a for a in answerers if a["this"])

    # the direct question's cutoff, from the training answers of this run
    a_tr = pd.read_parquet(inputs["embed"] / "answers.parquet", columns=["image_id", "question_id", "original", "p_yes"])
    a_tr = a_tr[a_tr.original.astype(int) == 1]
    P_tr = a_tr.pivot(index="image_id", columns="question_id", values="p_yes").loc[ids_tr]
    bm_tr = np.isin(lab_tr.c3.values, ["benign", "malignant"])
    direct_cut = vs.cutoff_for_sensitivity((lab_tr.c3.values[bm_tr] == "malignant").astype(int), P_tr["DQC01"].values[bm_tr], sens_t) if "DQC01" in P_tr else None
    F_tr = P_tr[qids].values.astype(float)

    main_tr = dxp["cuts"][f"{r0:g}"]
    short_tr = [d["no"] for d in main_tr["clusters"] if d.get("pass_default")]
    frozen = {
        "written": datetime.now().strftime("%Y-%m-%d-%H:%M:%S"), "run_id": ctx.run_id,
        "decision": str(v.decision),
        "training_images": len(ids_tr), "questions": Q,
        "stage_outputs": {k: ctx.stage_hashes.get(k) for k in ("manifest", "embed", "ridge", "qclusters", "dxclusters")},
        "final_models": frozen_models,
        "p_malignant_cutoff": {str(a["cfg"].name) + ", " + SOURCE_NAMES[str(a["cfg"].source)]: a["cutoff"] for a in answerers},
        "direct_question_cutoff": direct_cut,
        "clusters": {"definition": "Spearman's rho on P(yes) across the training images, complete linkage on 1 - |rho|; members reversed where they "
                                   "move against the central question; a cluster is named after the subtype with the highest one-versus-rest AUROC",
                     "main_cut": r0, "cuts": cm_["r_grid"], "clusters_at_main_cut": len(main_tr["clusters"]),
                     "single_questions_at_main_cut": len(main_tr["singles"]),
                     "payload_sha256_16": _sha(inputs["dxclusters"] / "payload.json")},
        "shortlist": {"thresholds": dflt, "meaning": "AUROC for the named subtype at least 0.5 + auroc_dist; two members each affirmed on at least "
                                                      "`yes` of the images; overlap at least `excess` above that of unrelated questions; summed "
                                                      "ridge weight at least `ridge`",
                      "clusters_on_training_shortlist": short_tr},
        "rarely_affirmed": {"band": cm_["rare"], "items": len(dxp["rare"]),
                            "strong_on_training": int(sum(r["strong_partner"] or r["strong_subtype"] for r in dxp["rare"]))},
        "rules_for_validation": {"min_n": min_n, "meaning": f"no AUROC for a subtype with fewer than {min_n} validation images, no share with a denominator "
                                                            f"below {min_n}; overlap measured from members affirmed on at least max({cm_['yes_floor']:g} of the "
                                                            f"images, {min_n}) images",
                                 "bootstrap": {"resamples": int(v.n_boot), "unit": "patient (ISIC patient_id where recorded, else lesion)", "interval": "2.5th to 97.5th percentile"},
                                 "sensitivity_target": sens_t},
    }
    (out / "frozen_spec.json").write_text(json.dumps(frozen, indent=2, default=float))
    write_frozen(out, frozen, classes)
    print(f"  frozen specification written ({len(frozen_models)} final models, {len(short_tr)} clusters on the training shortlist)", flush=True)

    # ================================================================ step 2: the validation images
    parts = []
    for p in v.parts:
        mp = pd.read_parquet(O / "manifest" / str(p.manifest) / "manifest.parquet")
        if set(mp.split) != {"val"}:
            raise SystemExit(f"valscore.parts '{p.key}': the manifest holds {sorted(set(mp.split))}, expected the validation split only")
        mp["part"] = str(p.key)
        parts.append(mp)
    man = pd.concat(parts, ignore_index=True)
    lab = load_labels(cfg, man)
    ids = list(lab.image_id)
    N = len(ids)
    part = man.part.values
    unshared_key = str(v.parts[0].key)
    y = np.array([classes.index(c) for c in lab.c10.values])
    g3 = lab.c3.values
    sub_n = np.bincount(y, minlength=K)
    sub_n_un = np.bincount(y[part == unshared_key], minlength=K)
    okk = sub_n >= min_n
    mv = meta.reindex(ids)
    derm = mv.image_type.eq("dermoscopic").values
    groups = vs.patient_groups(meta, ids)
    print(f"  {N} validation images ({(part == unshared_key).sum()} without a patient in training), {len(set(groups))} patients or lesions; "
          f"subtypes {sub_n.min()} to {sub_n.max()} images", flush=True)

    # ---------------- checks on the data before any score
    mt = meta.reindex(ids_tr)
    les_tr = set(mt.lesion_id.dropna()) | set(man_tr.patient_id.astype(str))
    les_v = set(mv.lesion_id.dropna()) | set(man.patient_id.astype(str))
    pat_tr = set(mt.patient_id.dropna())
    shared_pat = np.array([p in pat_tr for p in mv.patient_id.fillna("").values])
    checks = {"images_in_both_splits": len(set(ids) & set(ids_tr)), "lesions_in_both_splits": len(les_tr & les_v),
              "duplicate_validation_images": int(N - len(set(ids))),
              "validation_images_whose_patient_is_in_training": int(shared_pat.sum()),
              "of_which_in_the_shared_part": int((shared_pat & (part != unshared_key)).sum()),
              "class_counts": {c: int(n) for c, n in zip(classes, sub_n)}, "class_counts_unshared": {c: int(n) for c, n in zip(classes, sub_n_un)},
              "class_counts_training": {c: int(n) for c, n in zip(classes, np.bincount(y_tr, minlength=K))}}
    if checks["images_in_both_splits"] or checks["lesions_in_both_splits"] or checks["duplicate_validation_images"]:
        raise SystemExit(f"validation and training overlap: {checks}")

    q_tr = pd.read_parquet(inputs["embed"] / "questions.parquet")
    aligned = []

    def val_frame(a, name, cols=None):
        """One table of the validation images (rows in the order of ids) from an answering model's validation embeds."""
        fr = []
        for h in a["cfg"].val_embeds:
            d = O / "embed" / str(h)
            if not (d / "_DONE").exists():
                raise SystemExit(f"{a['cfg'].name}: no finished embed at {d}")
            fr.append(pd.read_parquet(d / name, columns=cols))
        return fr

    for a in answerers:
        c = a["cfg"]
        m10 = a["models"][("flat_10c", "all")]
        X = pd.concat(val_frame(a, f"X_image_{c.source}.parquet"))
        have = [i for i in ids if i in X.index]
        a["ids"] = have
        a["complete"] = len(have) == N
        qv = [pd.read_parquet(O / "embed" / str(h) / "questions.parquet") for h in c.val_embeds]
        same_q = all(list(q.question_id) == list(q_tr.question_id) and list(q.question) == list(q_tr.question) for q in qv)
        same_cols = all(list(pd.read_parquet(O / "embed" / str(h) / f"X_image_{c.source}.parquet").columns) == list(X.columns) for h in c.val_embeds)
        feat_ok = all(q in X.columns for q in m10["all_question_ids"])
        aligned.append({"answering model": str(c.name), "score": SOURCE_NAMES[str(c.source)], "validation_images_answered": len(have),
                        "questions_same_ids_text_and_order_as_training": bool(same_q), "same_columns_in_every_part": bool(same_cols),
                        "all_model_questions_present": bool(feat_ok), "missing_values": int(X.loc[have, m10["all_question_ids"]].isna().sum().sum())})
        if not (same_q and same_cols and feat_ok):
            raise SystemExit(f"{c.name}: the validation answers do not line up with the training questions: {aligned[-1]}")
        a["X"] = X
        an = pd.concat(val_frame(a, "answers.parquet", ["image_id", "question_id", "original", "p_yes"]))
        an = an[(an.original.astype(int) == 1) & (an.question_id == "DQC01")].set_index("image_id").p_yes
        a["direct"] = an.reindex(ids).values if len(an) else None
        if a["direct"] is not None:
            at = pd.read_parquet(a["ridge_dir"].parent.parent / "embed" / json.loads((a["ridge_dir"] / "stage_meta.json").read_text())["upstream"]["embed"] / "answers.parquet",
                                 columns=["image_id", "question_id", "original", "p_yes"])
            at = at[(at.original.astype(int) == 1) & (at.question_id == "DQC01")].set_index("image_id").p_yes.reindex(ids_tr).values
            a["direct_cut"] = vs.cutoff_for_sensitivity((lab_tr.c3.values[bm_tr] == "malignant").astype(int), at[bm_tr], sens_t)
    checks["question_alignment"] = aligned
    sm_tr = json.loads((inputs["embed"] / "stage_meta.json").read_text())["summary"]
    sm_v = [json.loads((O / "embed" / str(h) / "stage_meta.json").read_text())["summary"] for h in me["cfg"].val_embeds]
    checks["score_definition"] = {"training": sm_tr.get("scores_from"), "validation": [s.get("scores_from") for s in sm_v],
                                  "same": all(s.get("scores_from") == sm_tr.get("scores_from") for s in sm_v)}

    # ---------------- predictions of the frozen models
    pos_of = {i: k for k, i in enumerate(ids)}
    pred_rows = []
    for a in answerers:
        rows = np.array([pos_of[i] for i in a["ids"]])
        a["rows"] = rows
        a["P"] = {}
        for (task, st), m in a["models"].items():
            Xv = a["X"].loc[a["ids"], m["all_question_ids"]].values.astype(float)
            Pm = m["model"].predict_proba(Xv)
            full = np.full((N, Pm.shape[1]), np.nan)
            if task == "flat_10c":
                full[rows] = Pm[:, [list(m["classes"]).index(c) for c in classes]]
            else:
                full[rows] = Pm[:, [list(m["classes"]).index(c) for c in ("benign", "malignant")]]
            a["P"][(task, st)] = full
            cols = classes if task == "flat_10c" else ["benign", "malignant"]
            fr = pd.DataFrame(full[rows], columns=[f"p::{c}" for c in cols])
            fr.insert(0, "image_id", a["ids"])
            fr["answering_model"], fr["score"], fr["task"], fr["set"] = str(a["cfg"].name), SOURCE_NAMES[str(a["cfg"].source)], task, st
            pred_rows.append(fr)
    pd.concat(pred_rows, ignore_index=True).to_parquet(out / "predictions.parquet", index=False)

    bm = np.isin(g3, ["benign", "malignant"])
    y2 = (g3 == "malignant").astype(int)
    neg, pos = cfg.subtypes.pair
    kn, kp = classes.index(neg), classes.index(pos)
    nmm = np.isin(y, [kn, kp])
    subsets = {"all": np.ones(N, bool), "unshared": part == unshared_key}
    boots = {s: vs.boot_indices(groups[m], int(v.n_boot), rng) for s, m in subsets.items()}

    def score_answerer(a, mask):
        """Closure returning every headline score of one answering model on rows `sel` of the subset."""
        P10, P2 = a["P"][("flat_10c", "all")][mask], a["P"][("s1_2c", "all")][mask]
        yy, bb, y22, nm_, dq = y[mask], bm[mask], y2[mask], nmm[mask], (a["direct"][mask] if a["direct"] is not None else None)
        pm = collapse_malignant(P10, classes, grp3)
        snm = P10[:, kp] / (P10[:, kp] + P10[:, kn])

        def fn(ix):
            s = slice(None) if ix is None else ix
            t = vs.ten_scores(yy[s], P10[s])
            b = bb[s]
            two = vs.two_scores(y22[s][b], P2[s][b, 1], a["cutoff"]["cutoff"])
            o = {"bacc": t["bacc"], "f1": t["f1"], "accuracy": t["accuracy"], "top2": t["top2"], "top3": t["top3"],
                 "auroc": two["auroc"], "sens_at_cutoff": two["sens_at_cutoff"], "spec_at_cutoff": two["spec_at_cutoff"],
                 "auroc_ten_collapsed": vs.auroc(y22[s][b], pm[s][b]), "auroc_nm": vs.auroc((yy[s] == kp)[nm_[s]], snm[s][nm_[s]])}
            if dq is not None:
                d2 = vs.two_scores(y22[s][b], dq[s][b], a["direct_cut"])
                o |= {"direct_auroc": d2["auroc"], "direct_sens": d2["sens_at_cutoff"], "direct_spec": d2["spec_at_cutoff"]}
            return o
        return fn

    for a in answerers:
        a["res"], a["raw"] = {}, {}
        for s, m in subsets.items():
            if np.isnan(a["P"][("flat_10c", "all")][m]).any():
                continue                                   # this answering model has not answered every image of the subset
            a["res"][s], a["raw"][s] = vs.boot_scores(score_answerer(a, m), boots[s])
        print(f"  {a['cfg'].name}, {SOURCE_NAMES[str(a['cfg'].source)]}: " + "; ".join(
            f"{s}: balanced accuracy {r['bacc']['value']:.3f}, AUROC {r['auroc']['value']:.3f}" for s, r in a["res"].items()), flush=True)
    for a in answerers:
        a["vs_this"] = {}
        if a is me:
            continue
        for s in a["res"]:
            if s in me["res"]:
                a["vs_this"][s] = {k: vs.paired_difference(a["raw"][s][k], me["raw"][s][k], a["res"][s][k]["value"], me["res"][s][k]["value"])
                                   for k in ("bacc", "f1", "auroc")}

    # ---------------- this run in detail: per subtype, confusion, fewer questions, ROC
    P10 = me["P"][("flat_10c", "all")]
    pred = P10.argmax(1)
    cmx = vs.confusion(y, pred, K)
    fc = vs.from_confusion(cmx)
    sens_b = np.array([vs.from_confusion(vs.confusion(y[ix], pred[ix], K))["sens"] for ix in boots["all"]])
    per = []
    for k, c in enumerate(classes):
        row = cmx[k].astype(float).copy()
        row[k] = -1
        j = int(row.argmax())
        per.append({"subtype": c, "n": int(sub_n[k]), "n_unshared": int(sub_n_un[k]), "sens": float(fc["sens"][k]),
                    "sens_lo": float(np.nanquantile(sens_b[:, k], 0.025)), "sens_hi": float(np.nanquantile(sens_b[:, k], 0.975)),
                    "prec": float(fc["prec"][k]), "n_assigned": int(cmx[:, k].sum()), "f1": float(fc["f1_per"][k]),
                    "auroc": vs.auroc(y == k, P10[:, k]) if okk[k] else None, "confused": classes[j], "confused_share": float(cmx[k, j] / max(sub_n[k], 1))})
    wrong = pred != y
    gk = np.array([grp3[c] for c in classes])
    lk = np.array([lineage[c] for c in classes])
    ten = {s: {k: _iv(me["res"][s][k]) for k in ("bacc", "f1", "accuracy", "top2", "top3")} for s in me["res"]}
    ten |= {"per": per, "cm": cmx.tolist(), "errors_same_group": float((gk[pred[wrong]] == gk[y[wrong]]).mean()),
            "errors_same_lineage": float((lk[pred[wrong]] == lk[y[wrong]]).mean()), "n_errors": int(wrong.sum())}
    sets = []
    for st in sorted({s for (_, s) in me["models"]}, key=lambda s: (s != "all", s)):
        m10, m2 = me["models"][("flat_10c", st)], me["models"][("s1_2c", st)]
        Pa, Pb = me["P"][("flat_10c", st)], me["P"][("s1_2c", st)]
        r, _ = vs.boot_scores(lambda ix, Pa=Pa, Pb=Pb: (lambda s: {**{k: vs.ten_scores(y[s], Pa[s])[k] for k in ("bacc", "f1")},
                                                                  "auroc": vs.auroc(y2[s][bm[s]], Pb[s][bm[s], 1])})(slice(None) if ix is None else ix), boots["all"])
        fm = next(f for f in frozen_models if f["ridge"] == me["ridge_dir"].name and f["task"] == "flat_10c" and f["set"] == st)
        sets.append({"set": st, "n_questions": len(m10["question_ids"]), "lambda": fm["lambda"], "n_questions_2c": len(m2["question_ids"]),
                     "bacc": _iv(r["bacc"]), "f1": _iv(r["f1"]), "auroc": _iv(r["auroc"])})
    P2 = me["P"][("s1_2c", "all")][:, 1]
    pm = collapse_malignant(P10, classes, grp3)
    cut = me["cutoff"]["cutoff"]

    def roc(yv, sv, c=None):
        r = roc_points(yv, sv)
        if c is not None:
            call = sv >= c
            r["op"] = {"fpr": float(call[yv == 0].mean()), "tpr": float(call[yv == 1].mean()), "spec": float(1 - call[yv == 0].mean()), "cutoff": float(c)}
        else:
            r.pop("op", None)
        return r

    two = {s: {k: _iv(me["res"][s][k]) for k in ("auroc", "sens_at_cutoff", "spec_at_cutoff", "auroc_ten_collapsed", "auroc_nm", "direct_auroc", "direct_sens", "direct_spec") if k in me["res"][s]}
           for s in me["res"]}
    two |= {"n_benign": int((g3 == "benign").sum()), "n_malignant": int((g3 == "malignant").sum()), "n_indeterminate": int((g3 == "indeterminate").sum()),
            "n_benign_unshared": int(((g3 == "benign") & subsets["unshared"]).sum()), "n_malignant_unshared": int(((g3 == "malignant") & subsets["unshared"]).sum()),
            "cutoff": cut, "cutoff_per_repeat": me["cutoff"]["per_repeat"], "direct_cutoff": me.get("direct_cut"),
            "roc": {"two": roc(y2[bm], P2[bm], cut), "ten": roc(y2[bm], pm[bm])},
            "auroc_derm": vs.auroc(y2[bm & derm], P2[bm & derm]), "n_derm_bm": int((bm & derm).sum()),
            "nm": {"neg": neg, "pos": pos, "n_neg": int((y == kn).sum()), "n_pos": int((y == kp).sum())}}
    if me["direct"] is not None:
        two["roc"]["direct"] = roc(y2[bm], me["direct"][bm], me["direct_cut"])

    # ---------------- shuffled validation labels
    sh_b, sh_a = [], []
    for _ in range(int(v.n_perm)):
        ps = rng.permutation(N)
        sh_b.append(vs.ten_scores(y[ps], P10)["bacc"])
        sh_a.append(vs.auroc(y2[ps][bm[ps]], P2[bm[ps]]))
    checks["shuffled_validation_labels"] = {"n_perm": int(v.n_perm), "balanced_accuracy_mean": float(np.mean(sh_b)), "balanced_accuracy_max": float(np.max(sh_b)),
                                            "auroc_mean": float(np.mean(sh_a)), "auroc_max": float(np.max(sh_a))}

    # ---------------- the answers on the validation images (chapter I)
    av = pd.concat(val_frame(me, "answers.parquet", ["image_id", "question_id", "original", "p_yes", "confidence"]))
    av = av[av.original.astype(int) == 1]
    Pv = av.pivot(index="image_id", columns="question_id", values="p_yes").loc[ids]
    Cv = av.pivot(index="image_id", columns="question_id", values="confidence").loc[ids]
    F = Pv[qids].values.astype(float)
    if np.isnan(F).any():
        raise SystemExit("validation answers of this run have missing values")
    B = F >= 0.5
    nyes = B.sum(0)
    Cq = Cv[qids].values
    ans = {"n_answers": int(F.size), "yes_share": float(B.mean()), "p_hist": tp.value_hist(F.ravel()), "conf_hist": tp.value_hist(Cq.ravel()),
           "yes_by_subtype": [[_r(B[y == k, q].mean(), 4) if okk[k] else None for k in range(K)] for q in range(Q)],
           "yes_per_image": {"mean": float(B.sum(1).mean())},
           "never_yes": int((nyes == 0).sum()), "under_5pct": int((B.mean(0) < 0.05).sum()), "over_50pct": int((B.mean(0) > 0.5).sum()),
           "mean_conf": float(Cq.mean()), "topics": int(pd.Series(dxp["questions"]["topic"]).nunique()),
           "yes_share_training": float((F_tr >= 0.5).mean())}
    if me["direct"] is not None:
        dq = me["direct"]
        ans["direct"] = {"hist": {g: tp.value_hist(dq[g3 == g]) for g in GROUPS}, "n": {g: int((g3 == g).sum()) for g in GROUPS},
                         "yes_share": {g: float((dq[g3 == g] >= 0.5).mean()) for g in GROUPS}}

    # ---------------- the training clusters on the validation answers
    mu, sd = np.array(dxp["questions"]["p_mean"]), np.array(dxp["questions"]["p_sd"])
    sd[sd == 0] = 1.0
    Z = (F - mu) / sd
    R = qc.corr(qc.zscore(qc.ranks(F)))
    W = np.array(dxp["questions"]["ridge"], float)
    wt = pd.read_csv(inputs["ridge"] / "final_models" / "flat_10c_all_weights.csv").set_index("question_id")
    W = wt.loc[qids, [f"weight_{s}" for s in classes]].values.astype(float)
    topics = np.array(dxp["questions"]["topic"], dtype=object)
    floor = max(int(round(float(cm_["yes_floor"]) * N)), min_n)
    Aq = dx.auroc_matrix(Z, y, K)
    mask_row = lambda arr: [_r(x) if okk[k] else None for k, x in enumerate(arr)]

    def passes(pd_, ys, ex, rt):
        return bool(pd_ is not None and ex is not None and np.isfinite(ex) and pd_ >= dflt["auroc_dist"] and ys >= dflt["yes"] and ex >= dflt["excess"] and rt >= dflt["ridge"])

    cuts, S_main, groups_main = {}, None, None
    for rk, cutd in dxp["cuts"].items():
        tr_groups = cutd["clusters"] + cutd["singles"]
        arr = [{"members": np.array(t["members"]), "signs": np.array(t["signs"], float), "central": t["central"], "no": t["no"]} for t in tr_groups]
        desc, S = dx.describe_groups(arr, F, Z, R, y, K, W, topics, ids, floor, int(v.n_examples), float(rk))
        outc = {"clusters": [], "singles": []}
        for t, d in zip(tr_groups, desc):
            A = np.array(d["auroc"])
            Am = np.where(okk, A, np.nan)
            pres = int(t["pres"])
            others = Am.copy()
            others[pres] = np.nan
            p2 = int(np.nanargmax(others))
            o = {k: d[k] for k in ("no", "n", "members", "signs", "central", "n_topics", "set_aside", "examples")}
            o |= {k: _r(d[k]) for k in ("mean_abs_rho", "min_abs_rho", "same_prompt_pair_share", "yes_top", "yes_second", "overlap", "expected", "excess", "phi", "affirmed")}
            o |= {"pres": pres, "pres_auroc": _r(Am[pres]), "pres_dist": _r(Am[pres] - 0.5), "pres2": p2, "pres2_auroc": _r(Am[p2]), "pres_gap": _r(Am[pres] - Am[p2]),
                  "absent": int(np.nanargmin(Am)), "absent_auroc": _r(np.nanmin(Am)), "val_pres": int(np.nanargmax(Am)), "val_pres_auroc": _r(np.nanmax(Am)),
                  "sign_conflicts": d["sign_conflicts"],
                  "ridge_total": _r(t["ridge_total"]), "ridge_pres": _r(t["ridge_pres"]), "ridge": t["ridge"],
                  "yes": [_r(x, 4) for x in d["yes"]], "n_yes": [int(nyes[i]) for i in d["members"]],
                  "auroc": mask_row(A), "aff_sub": [_r(x, 4) if okk[k] else None for k, x in enumerate(d["aff_sub"])],
                  "tr": {k: t.get(k) for k in ("pres_auroc", "pres_gap", "absent", "absent_auroc", "yes_top", "yes_second", "overlap", "expected", "excess", "phi", "affirmed", "set_aside", "half_same_peak")}}
            o["tr"]["auroc"] = t["auroc"]
            o["pass_train"] = passes(t.get("pres_dist"), t.get("yes_second") or 0, t.get("excess"), t["ridge_total"]) if t["n"] >= 2 else False
            o["pass_val"] = passes(o["pres_dist"], o["yes_second"] or 0, o["excess"], t["ridge_total"]) if t["n"] >= 2 else False
            outc["clusters" if t["n"] >= 2 else "singles"].append(o)
        cuts[rk] = outc
        if abs(float(rk) - r0) < 1e-9:
            S_main, groups_main = S, tr_groups
    main = cuts[f"{r0:g}"]
    cl = main["clusters"]
    if [d["no"] for d in cl if d["pass_train"]] != short_tr:
        raise SystemExit("the training shortlist recomputed here differs from S17's")

    # rarely affirmed: the training list, its partners and subtypes, counted on validation
    rr = cm_["rare"]
    by_central = {d["central"]: d for d in main_tr["clusters"] + main_tr["singles"]}
    cl_tr = {d["no"]: d for d in main_tr["clusters"]}
    rare = []
    for r in dxp["rare"]:
        if r["kind"] == "question":
            on = B[:, r["ref"]]
        else:
            h = cl_tr[r["ref"]]
            on = dx.affirmed(B, h["members"], np.array(h["signs"]))
        n = int(on.sum())
        enough = n >= min_n
        row = {"kind": r["kind"], "ref": r["ref"], "n_yes": n, "enough": bool(enough), "top": r["top"], "partner_cluster": r["partner_cluster"],
               "partner_central": r["partner_central"], "partner_own": r["partner_own"],
               "tr": {k: r[k] for k in ("n_yes", "inside", "base", "top_share", "ratio", "strong_partner", "strong_subtype")}}
        inside = base = given = None
        pn = 0
        if r["partner_central"] is not None:
            h = by_central[r["partner_central"]]
            keep = [(m, s) for m, s in zip(h["members"], h["signs"]) if not (r["kind"] == "question" and m == r["ref"])]
            pon = dx.affirmed(B, [m for m, _ in keep], np.array([s for _, s in keep]))
            base, pn = float(pon.mean()), int(pon.sum())
            inside = float(pon[on].mean()) if enough else None
            given = float(on[pon].mean()) if pn >= min_n else None
        comp = dx.composition(on, y, K)
        ks = r["top"]
        row |= {"inside": _r(inside), "base": _r(base), "given": _r(given, 4), "cluster_n": pn, "rate": float(n / N),
                "within": _r(comp["within_subtype"][ks], 4) if okk[ks] else None, "top_sub_n": int(sub_n[ks]), "top_n": int(comp["count"][ks]), "top_share": _r(comp["share"][ks]) if enough else None,
                "top_base": float(sub_n[ks] / N), "ratio": _r(comp["ratio"][ks], 2) if enough else None,
                "comp_n": [int(x) for x in comp["count"]],
                "strong_partner": bool(inside is not None and inside >= rr["partner_inside"] and inside - base >= rr["partner_excess"]) if enough else None,
                "strong_subtype": bool(comp["share"][ks] >= rr["subtype_share"] and comp["ratio"][ks] >= rr["subtype_ratio"]) if enough else None}
        rare.append(row)

    # ---------------- checks on the clusters
    lab_tr_cl = np.empty(Q, int)
    for gi, d in enumerate(main_tr["clusters"] + main_tr["singles"]):
        lab_tr_cl[d["members"]] = gi
    from sklearn.metrics import adjusted_rand_score
    lab_v = vs.cluster_labels(F, r0, bool(cfg.qclusters.absolute))
    sub_ari, sub_keep = [], []
    for _ in range(int(v.n_subsample)):
        ix = rng.choice(len(F_tr), N, replace=False)
        ls = vs.cluster_labels(F_tr[ix], r0, bool(cfg.qclusters.absolute))
        sub_ari.append(float(adjusted_rand_score(lab_tr_cl, ls)))
        k_ = vs.pairs_kept(lab_tr_cl, ls)
        sub_keep.append(k_["of_which_together_new"] / max(k_["pairs_together_reference"], 1))
    kept = vs.pairs_kept(lab_tr_cl, lab_v)
    sh = dx.shuffled_label_auroc(S_main[:, :len(cl)], y, K, rng, int(v.n_perm))
    tr_short = [d for d in cl if d["pass_train"]]
    named_ok = [d for d in cl if d["pres_auroc"] is not None]
    checks["clusters"] = {
        "validation_clustering_ari_with_training": float(adjusted_rand_score(lab_tr_cl, lab_v)),
        "training_subsamples_of_validation_size_ari": {"n": int(v.n_subsample), "mean": float(np.mean(sub_ari)), "min": float(np.min(sub_ari)), "max": float(np.max(sub_ari))},
        "pairs_together_on_training": kept["pairs_together_reference"], "of_which_together_on_validation": kept["of_which_together_new"],
        "pairs_together_on_validation": kept["pairs_together_new"],
        "training_subsamples_share_of_pairs_kept": float(np.mean(sub_keep)),
        "clusters_on_validation": int(sum(np.bincount(lab_v)[1:] >= 2) if lab_v.min() >= 1 else sum(np.bincount(lab_v) >= 2)),
        "sign_conflicts_on_validation": {rk: int(sum(d["sign_conflicts"] for d in c["clusters"])) for rk, c in cuts.items()},
        "pairs_inside_clusters_on_validation": int(sum(d["n"] * (d["n"] - 1) // 2 for d in cl)),
        "training_shortlist": [d["no"] for d in tr_short], "of_which_pass_on_validation": [d["no"] for d in tr_short if d["pass_val"]],
        "pass_on_validation_not_on_training": [d["no"] for d in cl if d["pass_val"] and not d["pass_train"]],
        "named_subtype_is_highest_on_validation": {"n": int(sum(d["val_pres"] == d["pres"] for d in named_ok)), "of": len(named_ok)},
        "named_subtype_auroc_training_vs_validation": {"spearman": float(pd.Series([d["tr"]["pres_auroc"] for d in named_ok]).corr(pd.Series([d["pres_auroc"] for d in named_ok]), method="spearman")),
                                                       "mean_change": float(np.mean([d["pres_auroc"] - d["tr"]["pres_auroc"] for d in named_ok]))},
        "shuffled_labels": sh, "yes_floor_images": floor,
        "rare": {"items": len(rare), "with_enough_images": int(sum(r["enough"] for r in rare)),
                 "strong_on_training": int(sum(r["tr"]["strong_partner"] or r["tr"]["strong_subtype"] for r in rare)),
                 "strong_on_training_with_enough_images": int(sum((r["tr"]["strong_partner"] or r["tr"]["strong_subtype"]) and r["enough"] for r in rare)),
                 "of_which_strong_on_validation": int(sum((r["tr"]["strong_partner"] or r["tr"]["strong_subtype"]) and r["enough"] and (r["strong_partner"] or r["strong_subtype"]) for r in rare))}}

    # ---------------- training cross-validation beside validation
    cv = me["cv"]
    res = me["res"]["all"]
    cvv = [("Balanced accuracy, ten subtypes", cv["bacc"]["mean"], cv["bacc"]["sd"], res["bacc"]),
           ("Macro-F1, ten subtypes", cv["f1"]["mean"], cv["f1"]["sd"], res["f1"]),
           ("True subtype among the first three", cv["top3"], None, res["top3"]),
           ("AUROC, benign against malignant", cv["auroc"]["mean"], cv["auroc"]["sd"], res["auroc"]),
           ("Specificity at 95% sensitivity (validation: at the training cutoff)", cv["spec95"]["mean"], cv["spec95"]["sd"], res["spec_at_cutoff"]),
           ("Sensitivity at the training cutoff (target 0.95)", sens_t, None, res["sens_at_cutoff"]),
           ("AUROC, naevus against melanoma from the ten-subtype model", cv["nm"], None, res["auroc_nm"])]
    if "direct_auroc" in res and cv.get("direct"):
        cvv.append(("AUROC of the direct question", cv["direct"]["mean"], cv["direct"]["sd"], res["direct_auroc"]))
    cv_rows = [{"metric": m, "cv": float(c), "cv_sd": None if s is None else float(s), "val": r["value"], "lo": r["lo"], "hi": r["hi"]} for m, c, s, r in cvv]
    pd.DataFrame(cv_rows).rename(columns={"cv": "training cross-validation (mean over 25 folds)", "cv_sd": "sd over folds", "val": "validation",
                                          "lo": "validation 2.5%", "hi": "validation 97.5%"}).to_csv(out / "cv_against_validation.csv", index=False)

    # ---------------- tables
    cmp_rows = []
    for a in answerers:
        c = a["cfg"]
        row = {"name": str(c.name), "mode": str(c.mode), "score": SOURCE_NAMES[str(c.source)], "ridge": a["ridge_dir"].name, "this": a is me,
               "val_embeds": [str(h) for h in c.val_embeds], "n_answered": len(a["ids"]), "cutoff": a["cutoff"]["cutoff"],
               "cv": {"bacc": a["cv"]["bacc"]["mean"], "f1": a["cv"]["f1"]["mean"], "auroc": a["cv"]["auroc"]["mean"]}}
        for s in a["res"]:
            row[s] = {k: _iv(x) for k, x in a["res"][s].items()}
        row["vs_this"] = {s: {k: _iv(x) for k, x in d.items()} for s, d in a["vs_this"].items()}
        cmp_rows.append(row)
    flat = []
    for r in cmp_rows:
        for s, nm_ in (("all", f"all {N} validation images"), ("unshared", f"the {int(subsets['unshared'].sum())} without a patient in training")):
            if s not in r:
                continue
            x = r[s]
            f = lambda k: f"{x[k]['value']:.3f} ({x[k]['lo']:.3f} to {x[k]['hi']:.3f})" if k in x else ""
            d = r["vs_this"].get(s, {}).get("bacc")
            flat.append({"answering model": r["name"], "how asked": r["mode"], "score used": r["score"], "S10 output (frozen model)": r["ridge"], "images": nm_,
                         "balanced accuracy, ten subtypes": f("bacc"), "macro-F1, ten subtypes": f("f1"), "true subtype in first three": f("top3"),
                         "AUROC, benign against malignant": f("auroc"), "specificity at the training cutoff": f("spec_at_cutoff"),
                         "sensitivity at the training cutoff": f("sens_at_cutoff"), "AUROC of the direct question": f("direct_auroc"),
                         "balanced accuracy minus this run's": "" if d is None else f"{d['value']:+.3f} ({d['lo']:+.3f} to {d['hi']:+.3f})",
                         "share of resamples in which it is higher": "" if d is None else f"{d['share_higher']:.3f}"})
    pd.DataFrame(flat).to_csv(out / "answerers_validation.csv", index=False)
    pd.DataFrame([{"images": s, **{k: x["value"] for k, x in me["res"][s].items()}, **{k + "_lo": x["lo"] for k, x in me["res"][s].items()},
                   **{k + "_hi": x["hi"] for k, x in me["res"][s].items()}} for s in me["res"]]).to_csv(out / "headline.csv", index=False)
    pd.DataFrame(per).to_csv(out / "tenclass_per_subtype.csv", index=False)
    pd.DataFrame(cmx, index=classes, columns=classes).to_csv(out / "tenclass_confusion.csv")
    pd.DataFrame([{"questions": s["set"], "n_questions": s["n_questions"], "lambda": s["lambda"],
                   **{f"{k}{suf}": s[k][x] for k in ("bacc", "f1", "auroc") for suf, x in (("", "value"), ("_lo", "lo"), ("_hi", "hi"))}} for s in sets]).to_csv(out / "question_sets.csv", index=False)
    qtext = dxp["questions"]["text"]
    mt_ = lambda d: " | ".join(("(reversed) " if s < 0 else "") + qtext[i] for i, s in zip(d["members"], d["signs"]))
    ctab = pd.DataFrame([{"cluster": d["no"], "n_questions": d["n"], "questions": mt_(d), "named_after_most_present_in_training": classes[d["pres"]],
                          "auroc_named_subtype_training": d["tr"]["pres_auroc"], "auroc_named_subtype_validation": d["pres_auroc"],
                          "highest_subtype_on_validation": classes[d["val_pres"]], "most_absent_in_validation": classes[d["absent"]], "auroc_most_absent_validation": d["absent_auroc"],
                          "yes_rate_highest_training": d["tr"]["yes_top"], "yes_rate_highest_validation": d["yes_top"],
                          "yes_rate_second_training": d["tr"]["yes_second"], "yes_rate_second_validation": d["yes_second"],
                          "overlap_validation": d["overlap"], "expected_validation": d["expected"],
                          "excess_overlap_training": d["tr"]["excess"], "excess_overlap_validation": d["excess"], "phi_validation": d["phi"],
                          "share_of_images_affirmed_validation": d["affirmed"], "ridge_total_trained_model": d["ridge_total"],
                          "on_training_shortlist": d["pass_train"], "passes_on_validation": d["pass_val"],
                          **{f"auroc_validation_{c}": d["auroc"][k] for k, c in enumerate(classes)}} for d in cl])
    ctab.to_csv(out / "clusters_validation.csv", index=False)
    ctab[ctab.on_training_shortlist].to_csv(out / "shortlist_validation.csv", index=False)
    by_c = {d["central"]: d for d in main_tr["clusters"] + main_tr["singles"]}

    def occurs_with(r):
        if r["partner_central"] is None:
            return ""
        h = by_c[r["partner_central"]]
        return (f"cluster {h['no']}: " if h["n"] >= 2 else "single question: ") + qtext[h["central"]] + (" (without this finding)" if r["partner_own"] else "")

    pd.DataFrame([{"finding": qtext[r["ref"]] if r["kind"] == "question" else f"cluster {r['ref']}: " + qtext[cl_tr[r["ref"]]["central"]],
                   "finding_is": r["kind"], "all_questions_of_the_finding": qtext[r["ref"]] if r["kind"] == "question" else mt_(cl_tr[r["ref"]]),
                   "subtype_it_points_to": classes[r["top"]],
                   "images_with_the_finding_validation": r["n_yes"], "images_with_the_finding_training": r["tr"]["n_yes"],
                   "frequency_in_that_subtype": r["within"], "frequency_in_all_images": r["rate"], "images_of_that_subtype": r["top_sub_n"],
                   "share_of_images_with_the_finding_that_are_that_subtype": r["top_share"], "that_subtype_share_of_all_images": r["top_base"],
                   "share_of_images_with_the_finding_that_are_that_subtype_training": r["tr"]["top_share"],
                   "cluster_it_occurs_with": occurs_with(r),
                   "frequency_when_that_cluster_is_present": r["given"], "images_on_which_that_cluster_is_present": r["cluster_n"],
                   "share_of_the_findings_images_on_which_the_cluster_is_also_present": r["inside"], "cluster_share_of_all_images": r["base"],
                   "share_of_the_findings_images_on_which_the_cluster_is_also_present_training": r["tr"]["inside"],
                   "strongly_associated_on_training": bool(r["tr"]["strong_partner"] or r["tr"]["strong_subtype"]),
                   "strongly_associated_on_validation": None if not r["enough"] else bool(r["strong_partner"] or r["strong_subtype"])} for r in rare]).to_csv(out / "rare_yes_validation.csv", index=False)
    (out / "checks.json").write_text(json.dumps(checks, indent=2, default=float))

    # ---------------- payload for the page
    # three validation images for the graphical abstract: in each group, the image whose P(malignant) is the group's median
    ga = []
    for g, sub in (("benign", neg), ("indeterminate", None), ("malignant", pos)):
        m_ = (g3 == g) & ((lab.c10.values == sub) if sub else True)
        ix = np.where(m_)[0]
        i = int(ix[np.argsort(P2[ix], kind="stable")[len(ix) // 2]])
        ga.append({"id": ids[i], "group": g, "s": int(y[i]), "p_malignant": float(P2[i]), "p_yes": [round(float(x), 2) for x in F[i]]})
    ex = sorted({i for c in cuts.values() for d in c["clusters"] + c["singles"] for i in d["examples"]} | {g["id"] for g in ga})
    pth = man.set_index("image_id").path
    payload = {
        "meta": {"n_images": N, "n_unshared": int(subsets["unshared"].sum()), "n_questions": Q, "subtypes": classes, "groups3": grp3l,
                 "sub_n": [int(x) for x in sub_n], "sub_n_unshared": [int(x) for x in sub_n_un], "sub_n_training": [int(x) for x in np.bincount(y_tr, minlength=K)],
                 "n_training": len(ids_tr), "min_n": min_n, "n_boot": int(v.n_boot), "n_patient_groups": int(len(set(groups))), "n_derm": int(derm.sum()),
                 "lineage": [lineage[c] for c in classes], "sens_target": sens_t, "decision": str(v.decision), "parts": [{"key": str(p.key), "name": str(p.name), "manifest": str(p.manifest)} for p in v.parts]},
        "frozen": frozen, "ans": ans,
        "cl": {"meta": cm_ | {"n_images": N, "n_images_training": cm_["n_images"], "yes_floor_images": floor},
               "questions": {"id": qids, "text": qtext, "topic": dxp["questions"]["topic"], "n_yes": [int(x) for x in nyes], "n_yes_training": dxp["questions"]["n_yes"],
                             "auroc": [mask_row(Aq[q]) for q in range(Q)], "ridge": dxp["questions"]["ridge"]},
               "cuts": cuts, "rare": rare, "checks": checks["clusters"], "train_checks": dxp["checks"]},
        "ten": ten, "sets": sets, "two": two, "cmp": cmp_rows, "cv_vs_val": cv_rows, "checks": checks, "ga": ga,
        "examples": {i: {"path": str(pth[i]), "s": int(y[pos_of[i]])} for i in ex}}
    (out / "payload.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=float))
    write_summary(out, payload, classes)
    cc = checks["clusters"]
    return {"n_validation_images": N, "balanced_accuracy_10": round(res["bacc"]["value"], 3), "macro_f1_10": round(res["f1"]["value"], 3),
            "auroc_2c": round(res["auroc"]["value"], 3), "training_shortlist": len(cc["training_shortlist"]), "still_pass_on_validation": len(cc["of_which_pass_on_validation"]),
            "ari_validation_vs_training_clusters": round(cc["validation_clustering_ari_with_training"], 3),
            "key_metric": f"validation ({N} images): ten subtypes bal. acc. {res['bacc']['value']:.3f}, macro-F1 {res['f1']['value']:.3f}; benign against malignant AUROC "
                          f"{res['auroc']['value']:.3f}; {len(cc['of_which_pass_on_validation'])} of {len(cc['training_shortlist'])} shortlisted clusters still pass"}


def write_frozen(out, fz, classes):
    L = ["# What was fixed on the training images before the validation images were scored", "",
         f"Written {fz['written']} by run {fz['run_id']}, before any validation label was read by this stage. {fz['decision']}", "",
         f"Everything below comes from the {fz['training_images']} training images and their {fz['questions']} questions "
         f"(stage outputs: {', '.join(f'{k} `{h}`' for k, h in fz['stage_outputs'].items())}).", "",
         "## Final models", "",
         "Ridge (L2-penalised logistic regression) fitted by S10 on all training images, lambda chosen by grouped cross-validation on those images. "
         "The files were written when S10 ran and have not been touched since; their hashes are recorded so that a later change would show.", "",
         "| answering model | score | task | questions | lambda | training images | S10 output | file written | sha256 (first 16) |", "|---|---|---|---|---|---|---|---|---|"]
    names = {"s1_2c": "benign against malignant", "flat_10c": "ten subtypes"}
    for m in fz["final_models"]:
        L.append(f"| {m['answering model']} | {m['score']} | {names.get(m['task'], m['task'])} | {m['set']} ({m['n_questions']}) | {m['lambda']:.0f} | {m['n_training_images']} | "
                 f"`{m['ridge']}` | {m['file_written']} | `{m['file_sha256_16']}` |")
    L += ["", "## Cutoffs", "",
          f"P(malignant) at which {100 * fz['rules_for_validation']['sensitivity_target']:.0f}% of malignant training images are called malignant, read from S10's "
          "out-of-fold predictions (one value per repeat of the cross-validation; the mean is the frozen cutoff):", ""]
    for k, c in fz["p_malignant_cutoff"].items():
        L.append(f"- {k}: {c['cutoff']:.4f} (per repeat {', '.join(f'{x:.4f}' for x in c['per_repeat'])})")
    if fz["direct_question_cutoff"] is not None:
        L.append(f"- The direct question of this run (stated P(yes), training answers): {fz['direct_question_cutoff']:.3f}")
    c, s, r, ru = fz["clusters"], fz["shortlist"], fz["rarely_affirmed"], fz["rules_for_validation"]
    t = s["thresholds"]
    L += ["", "## Clusters", "",
          f"{c['definition']}. Main cut |rho| = {c['main_cut']:g} ({c['clusters_at_main_cut']} clusters, {c['single_questions_at_main_cut']} single questions); also computed at "
          f"{', '.join(f'{x:g}' for x in c['cuts'])}. Members, directions and names are those in S17's payload (sha256 `{c['payload_sha256_16']}`).", "",
          f"Shortened list: AUROC for the named subtype at least {0.5 + t['auroc_dist']:g}; two members each affirmed on at least {100 * t['yes']:g}% of the images; "
          f"yes/no overlap at least {t['excess']:g} above that of unrelated questions; summed ridge weight at least {t['ridge']:g}. "
          f"On the training images: clusters {', '.join(str(x) for x in s['clusters_on_training_shortlist'])}.", "",
          f"Rarely affirmed: affirmed on at least {r['band']['min_images']} training images and on fewer than {100 * r['band']['max_share']:g}% of them; {r['items']} items, "
          f"{r['strong_on_training']} strongly associated on training (at least {100 * r['band']['partner_inside']:g}% of the \"yes\" images are images on which a common cluster is also affirmed, "
          f"{100 * r['band']['partner_excess']:g} points above that cluster's share of all images, or one subtype with at least {100 * r['band']['subtype_share']:g}% of them and "
          f"{r['band']['subtype_ratio']:g} times its share). Each finding keeps the cluster and the subtype it was tied to on the training images.", "",
          "## Rules for the validation numbers", "",
          f"- {ru['meaning'][0].upper() + ru['meaning'][1:]}.",
          f"- Uncertainty: {ru['bootstrap']['resamples']} bootstrap resamples of the validation images by {ru['bootstrap']['unit']}; intervals are the {ru['bootstrap']['interval']}.",
          "- Nothing is refitted, retuned or reselected on the validation images."]
    (out / "frozen_spec.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def write_summary(out, p, classes):
    m, ten, two, ch, cc = p["meta"], p["ten"], p["two"], p["checks"], p["checks"]["clusters"]
    iv = lambda x, d=3: "n/a" if x is None or x.get("value") is None else f"{x['value']:.{d}f} ({x['lo']:.{d}f} to {x['hi']:.{d}f})"
    f = lambda x, d=3: "n/a" if x is None else f"{x:.{d}f}"
    sh = ch["shuffled_validation_labels"]
    sa = cc["training_subsamples_of_validation_size_ari"]
    L = ["# S19 Valscore: the frozen models and clusters on the validation images", "",
         f"{m['n_images']} validation images ({m['n_unshared']} without a patient in the training split), {m['n_patient_groups']} patients or lesions, scored once. "
         f"{m['decision']} What was fixed beforehand is in [frozen_spec.md](frozen_spec.md). Intervals are the 2.5th to 97.5th percentiles of {m['n_boot']} "
         "bootstrap resamples by patient.", "",
         "## Checks that the scoring did what it should", "",
         f"- Images in both the training and the validation split: {ch['images_in_both_splits']}; lesions in both: {ch['lesions_in_both_splits']}; duplicated validation images: {ch['duplicate_validation_images']}.",
         f"- Validation images whose patient also has training images: {ch['validation_images_whose_patient_is_in_training']} ({ch['of_which_in_the_shared_part']} of them in the part set up for that; "
         "the rest have no recorded patient or none in training).",
         "- Questions the same (ids, wording, order) in the training and validation answers, and every question of the model present: "
         + "; ".join(f"{a['answering model']} ({a['score']}): {'yes' if a['questions_same_ids_text_and_order_as_training'] and a['all_model_questions_present'] else 'NO'}, "
                     f"{a['validation_images_answered']} images, {a['missing_values']} missing values" for a in ch["question_alignment"]) + ".",
         f"- Scores computed the same way in training and validation answers of this run: {'yes' if ch['score_definition']['same'] else 'NO'} ({ch['score_definition']['training']}).",
         "- Validation images per subtype: " + ", ".join(f"{c} {n}" for c, n in ch["class_counts"].items()) + ".",
         f"- With the validation labels shuffled ({sh['n_perm']} times): balanced accuracy {f(sh['balanced_accuracy_mean'])} on average (chance 0.100), "
         f"benign-against-malignant AUROC {f(sh['auroc_mean'])} (chance 0.500).",
         f"- Clustering the validation answers afresh and comparing with the training clusters: adjusted Rand index {f(cc['validation_clustering_ari_with_training'], 2)}. "
         f"The yardstick is a random {m['n_images']} of the training images clustered the same way: {f(sa['mean'], 2)} on average ({f(sa['min'], 2)} to {f(sa['max'], 2)} over {sa['n']} draws). "
         f"Of the {cc['pairs_together_on_training']} pairs of questions that share a training cluster, {cc['of_which_together_on_validation']} share one on validation "
         f"(training subsamples keep {100 * cc['training_subsamples_share_of_pairs_kept']:.0f}%).",
         f"- Reversed members: pairs inside a training cluster that correlate against the cluster's direction on validation, at the main cut: "
         f"{cc['sign_conflicts_on_validation'][format(p['cl']['meta']['r_main'], 'g')]} of {cc['pairs_inside_clusters_on_validation']}.",
         f"- Cluster AUROCs with shuffled validation labels: a cluster's highest distance from 0.5 reaches {f(cc['shuffled_labels']['best_dist_95'])} in 5% of shuffles.", "",
         "## Training cross-validation beside validation", "",
         "| score | training cross-validation (sd over folds) | validation (interval) |", "|---|---|---|"]
    for r in p["cv_vs_val"]:
        L.append(f"| {r['metric']} | {f(r['cv'])}{'' if r['cv_sd'] is None else ' (' + f(r['cv_sd']) + ')'} | {iv({'value': r['val'], 'lo': r['lo'], 'hi': r['hi']})} |")
    L += ["", "## Results on the validation images", "", "### Ten subtypes", "",
          "| images | balanced accuracy | macro-F1 | accuracy | true subtype in first two | in first three |", "|---|---|---|---|---|---|"]
    for s, nm in (("all", f"all {m['n_images']}"), ("unshared", f"{m['n_unshared']} without a patient in training")):
        if s in ten:
            L.append(f"| {nm} | {iv(ten[s]['bacc'])} | {iv(ten[s]['f1'])} | {iv(ten[s]['accuracy'])} | {iv(ten[s]['top2'])} | {iv(ten[s]['top3'])} |")
    L += ["", f"An AUROC is not given for a subtype with fewer than {m['min_n']} validation images.", "",
          "| subtype | images | sensitivity (interval) | precision | AUROC against the rest | most often taken for |", "|---|---|---|---|---|---|"]
    for r in ten["per"]:
        L.append(f"| {r['subtype']} | {r['n']} | {r['sens']:.2f} ({r['sens_lo']:.2f} to {r['sens_hi']:.2f}) | {r['prec']:.2f} | {f(r['auroc'])} | {r['confused']} ({100 * r['confused_share']:.0f}%) |")
    L += ["", "Fewer questions (the lasso's choice was made on the training images):", "", "| questions | balanced accuracy | macro-F1 | AUROC, benign against malignant |", "|---|---|---|---|"]
    for s in p["sets"]:
        L.append(f"| {s['set']} ({s['n_questions']}) | {iv(s['bacc'])} | {iv(s['f1'])} | {iv(s['auroc'])} |")
    a = two["all"]
    L += ["", "### Benign against malignant, and naevus against melanoma", "",
          f"{two['n_benign']} benign and {two['n_malignant']} malignant validation images. Ridge trained on the two groups: AUROC {iv(a['auroc'])}. At the cutoff fixed on the "
          f"training images (P(malignant) >= {two['cutoff']:.3f}): sensitivity {iv(a['sens_at_cutoff'])}, specificity {iv(a['spec_at_cutoff'])}. The ten-subtype model read as benign "
          f"against malignant: {iv(a['auroc_ten_collapsed'])}. The direct question: AUROC {iv(a.get('direct_auroc'))}. {two['nm']['neg']} against {two['nm']['pos']} "
          f"({two['nm']['n_neg']} and {two['nm']['n_pos']} images), from the ten-subtype model: {iv(a['auroc_nm'])}.", "",
          "### The answering models", "",
          "Each model's own frozen ridge on its own validation answers.", "",
          "| answering model | score | images | balanced accuracy, ten subtypes | macro-F1 | AUROC, benign against malignant | balanced accuracy minus this run's |", "|---|---|---|---|---|---|---|"]
    for r in p["cmp"]:
        for s, nm in (("all", str(m["n_images"])), ("unshared", str(m["n_unshared"]))):
            if s in r:
                d = r["vs_this"].get(s, {}).get("bacc")
                L.append(f"| {r['name']} | {r['score']} | {nm} | {iv(r[s]['bacc'])} | {iv(r[s]['f1'])} | {iv(r[s]['auroc'])} | "
                         f"{'this run' if d is None else f'{d['value']:+.3f} ({d['lo']:+.3f} to {d['hi']:+.3f})'} |")
    cl = p["cl"]["cuts"][format(p["cl"]["meta"]["r_main"], "g")]["clusters"]
    q = p["cl"]["questions"]["text"]
    nm_ = cc["named_subtype_is_highest_on_validation"]
    na = cc["named_subtype_auroc_training_vs_validation"]
    L += ["", "### The training clusters on the validation answers", "",
          f"Of the {len(cc['training_shortlist'])} clusters on the training shortlist, {len(cc['of_which_pass_on_validation'])} pass the same thresholds on the validation images"
          + (f"; passing on validation without being on the training list: cluster {', '.join(map(str, cc['pass_on_validation_not_on_training']))}" if cc["pass_on_validation_not_on_training"] else "")
          + f". In {nm_['n']} of {nm_['of']} clusters the subtype the cluster was named after on training is also the one with the highest AUROC on validation; "
          f"the AUROC for the named subtype changes by {na['mean_change']:+.3f} on average (rank correlation between training and validation {na['spearman']:.2f}).", "",
          "| cluster | questions | named after | AUROC training | AUROC validation | excess overlap training | validation | two members' yes rate, validation | passes on validation |", "|---|---|---|---|---|---|---|---|---|"]
    for d in [d for d in cl if d["pass_train"]] + [d for d in cl if d["pass_val"] and not d["pass_train"]]:
        L.append(f"| {d['no']}{'' if d['pass_train'] else ' (not on the training list)'} | {'; '.join(('(reversed) ' if s < 0 else '') + q[i] for i, s in zip(d['members'], d['signs']))} | {classes[d['pres']]} | "
                 f"{f(d['tr']['pres_auroc'])} | {f(d['pres_auroc'])} | {f(d['tr']['excess'], 2)} | {f(d['excess'], 2)} | {100 * d['yes_top']:.1f}%, {100 * d['yes_second']:.1f}% | {'yes' if d['pass_val'] else 'no'} |")
    rr = cc["rare"]
    L += ["", f"Rarely affirmed questions and clusters: {rr['items']} on the training list, {rr['with_enough_images']} affirmed on at least {m['min_n']} validation images. "
          f"Of the {rr['strong_on_training_with_enough_images']} that were strongly associated on training and have enough validation images, "
          f"{rr['of_which_strong_on_validation']} are strongly associated on validation by the same rules.", "",
          "## Files", "",
          "- frozen_spec.md, frozen_spec.json; headline.csv; answerers_validation.csv; tenclass_per_subtype.csv; tenclass_confusion.csv; question_sets.csv; "
          "clusters_validation.csv; shortlist_validation.csv; rare_yes_validation.csv; cv_against_validation.csv; checks.json; predictions.parquet."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
