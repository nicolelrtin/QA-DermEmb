"""S21 Skintone: case study 1, performance of the frozen models by skin tone.

Everything here is post hoc on the models, the cutoff and the clusters that S19 valscore fixed on the training images
and scored on 2026-12-03. Nothing is refitted, retuned or reselected, and the test split is not read (the stage stops if
a test image reaches it). Run under the training experiments, like S19.

  A composition   recorded Fitzpatrick skin type (ISIC metadata; there is no race, ethnicity or Monk tone) in the
                  training and the validation images: counts and shares per type and "not recorded", by subtype, by
                  image type and by contributing institution. Training: composition only.
  B validation    the frozen models on the validation images of each recorded type: first-choice and first-three
                  accuracy of the ten-subtype model; sensitivity, specificity (at the frozen cutoff) and AUROC of the
                  benign-against-malignant model; on all image types and on dermoscopic images alone. A score is given
                  where its count reaches skintone.min_n, otherwise the count only. Bootstrap by patient.
  C stress test   benign lesion images of recorded type IV, V and VI from the ISIC Archive, outside the 10,000-image
                  set, with type I and II controls from the same collection (python -m qaemb.isic_fitzpatrick; data
                  config D5_isic_fitz_stress), answered by Sonnet (skintone.stress.answerers). All images are benign,
                  so the measure is specificity at the frozen cutoff (recall is undefined, precision 0 by construction),
                  by skin type and by kind of image, beside the benign validation images and the controls; the subtype
                  the ten-subtype model names first; and which answers drove the false alarms: per question, frozen
                  coefficient x standardised answer score, images called malignant against images correctly cleared
                  within types IV to VI. It says nothing about missed cancers.
  D tone estimate the individual typology angle from a border band of the image (qaemb/models/skintone.py), compared
                  with the recorded type on every labelled image available outside the test split; applied to the
                  unlabelled images only if it agrees well enough (skintone.ita.apply_min_rho), which is decided here
                  and reported either way.
Also: what the ISIC Archive holds per skin type and diagnosis, which is why C cannot measure sensitivity.

Outputs: composition.csv, composition_by_subtype.csv, validation_by_type.csv, validation_subtype_by_type.csv,
archive_by_type.csv, stress_selection.csv, stress_specificity.csv, stress_assigned_subtype.csv, stress_drivers.csv,
stress_drivers_subtype.csv, stress_answers_by_type.csv, stress_tone_questions.csv, stress_predictions.csv, stress_clusters.csv, tone_validation.csv, tone_estimates.csv, checks.json, payload.json (for the page), summary.md.
"""
import json
import re

import numpy as np
import pandas as pd

from ..config import ROOT, file_hash
from ..models import skintone as st
from ..models import valscore as vs
from .s6_classify import SOURCE_NAMES, load_labels

UPSTREAM = ["manifest", "embed", "ridge", "dxclusters", "valscore"]
VERSION = 4
FITZ = st.FITZ
NR = "not recorded"
METRICS = ["top1", "top3", "sens", "spec", "auroc"]
ARCHIVE = ROOT / "data" / "isic_fitzpatrick"


def _done(cfg, h):
    return h is not None and (ROOT / cfg.paths.out_root / "embed" / str(h) / "_DONE").exists()


def key(cfg, ctx) -> dict:
    s = cfg.skintone
    f = lambda p: file_hash(p) if p.exists() else None
    return {"skintone": s, "valscore_parts": cfg.valscore.parts, "valscore_answerers": cfg.valscore.answerers, "seed": cfg.seed,
            "metadata_sha": file_hash(ROOT / cfg.explore.metadata), "stress_manifest": f(ROOT / s.stress.root / "manifest.csv"),
            "archive": f(ARCHIVE / "archive_fitzpatrick.csv"), "n_thumbs": len(list((ARCHIVE / "thumbs").glob("*.jpg"))),
            "done": {str(a.name): _done(cfg, a.embed) for a in s.stress.answerers}}


def run(cfg, out, inputs, ctx) -> dict:
    with pd.option_context("future.infer_string", False):
        return _run(cfg, out, inputs, ctx)


def _iv(d):
    return None if d is None else {k: (None if v is None else round(float(v), 4)) for k, v in d.items()}


def _run(cfg, out, inputs, ctx) -> dict:
    import joblib
    from joblib import Parallel, delayed

    s = cfg.skintone
    O = ROOT / cfg.paths.out_root
    rng = np.random.default_rng(cfg.seed)
    min_n, n_boot = int(s.min_n), int(s.n_boot)
    vp = json.loads((inputs["valscore"] / "payload.json").read_text())
    classes, grp3l = vp["meta"]["subtypes"], vp["meta"]["groups3"]
    K = len(classes)
    frozen = json.loads((inputs["valscore"] / "frozen_spec.json").read_text())
    meta = pd.read_csv(ROOT / cfg.explore.metadata, dtype=str, keep_default_na=False).set_index("isic_id")
    checks = {}

    # ---------------- the images: training (composition only) and validation; never test
    man_tr = pd.read_parquet(inputs["manifest"] / "manifest.parquet")
    man_v = pd.concat([pd.read_parquet(O / "manifest" / str(p.manifest) / "manifest.parquet") for p in cfg.valscore.parts], ignore_index=True)
    if set(man_tr.split) != {"train"} or set(man_v.split) != {"val"}:
        raise SystemExit(f"skintone reads training and validation images only; found {sorted(set(man_tr.split) | set(man_v.split))}")
    src = pd.read_csv(ROOT / cfg.data.root / cfg.data.manifest, dtype=str, keep_default_na=False)
    test_ids = set(src.isic_id[src.split == "test"])
    if test_ids & (set(man_tr.image_id) | set(man_v.image_id)):
        raise SystemExit("a test image reached the skin-tone stage")
    lab_tr, lab_v = load_labels(cfg, man_tr), load_labels(cfg, man_v)
    ids_tr, ids = list(lab_tr.image_id), list(lab_v.image_id)
    N = len(ids)
    y_tr = np.array([classes.index(c) for c in lab_tr.c10.values])
    y = np.array([classes.index(c) for c in lab_v.c10.values])
    y2 = np.where(lab_v.c3.values == "malignant", 1, np.where(lab_v.c3.values == "benign", 0, -1))
    fz = lambda i: meta.fitzpatrick_skin_type.reindex(i).replace("", NR).fillna(NR).values
    f_tr, f_v = fz(ids_tr), fz(ids)
    derm_v = meta.image_type.reindex(ids).eq("dermoscopic").values
    groups = vs.patient_groups(pd.read_csv(ROOT / cfg.explore.metadata, dtype={"patient_id": str, "lesion_id": str}).set_index("isic_id"), ids)

    # ================================================================ A composition
    comp, comp_rows, sub_rows = {}, [], []
    for split, i_, f_, y_ in (("training", ids_tr, f_tr, y_tr), ("validation", ids, f_v, y)):
        m_ = meta.reindex(i_)
        n = len(i_)
        cnt = {t: int((f_ == t).sum()) for t in FITZ + [NR]}
        rec = n - cnt[NR]
        by_sub = [[int(((y_ == k) & (f_ == t)).sum()) for t in FITZ + [NR]] for k in range(K)]
        it = m_.image_type.replace("", "not stated").values
        inst = m_.attribution.replace("", "not stated").values
        recm = f_ != NR
        comp[split] = {"n": n, "n_recorded": rec, "counts": cnt, "by_subtype": by_sub,
                       "image_type": {t: {k: int(((f_ == t) & (it == k)).sum()) for k in sorted(set(it[recm]))} for t in FITZ},
                       "institution": {t: {k: int(((f_ == t) & (inst == k)).sum()) for k in sorted(set(inst[recm]))} for t in FITZ},
                       "image_type_all": {k: int((it == k).sum()) for k in sorted(set(it))},
                       "image_type_recorded": {k: int(((it == k) & recm).sum()) for k in sorted(set(it[recm]))},
                       "institutions_recorded": {k: int(((inst == k) & recm).sum()) for k in sorted(set(inst[recm]))}}
        for t in FITZ + [NR]:
            comp_rows.append({"split": split, "recorded_fitzpatrick_type": t, "images": cnt[t], "share_of_all_images": cnt[t] / n,
                              "share_of_images_with_a_recorded_type": None if t == NR or not rec else cnt[t] / rec,
                              "dermoscopic": int(((f_ == t) & (it == "dermoscopic")).sum()), "clinical": int(((f_ == t) & (it != "dermoscopic")).sum())})
        for k in range(K):
            sub_rows.append({"split": split, "subtype": classes[k]} | {t: by_sub[k][j] for j, t in enumerate(FITZ + [NR])})
    pd.DataFrame(comp_rows).to_csv(out / "composition.csv", index=False)
    pd.DataFrame(sub_rows).to_csv(out / "composition_by_subtype.csv", index=False)
    print(f"  recorded type: {comp['training']['n_recorded']} of {len(ids_tr)} training and {comp['validation']['n_recorded']} of {N} validation images", flush=True)

    # ================================================================ B validation by recorded type
    pr = pd.read_parquet(inputs["valscore"] / "predictions.parquet")
    this = next(a for a in cfg.valscore.answerers if str(a.ridge) == "this")
    this_name, this_score = str(this.name), SOURCE_NAMES[str(this.source)]
    sel = lambda nm, sc, task: pr[(pr.answering_model == nm) & (pr.score == sc) & (pr.task == task) & (pr.set == "all")].set_index("image_id")
    P10 = sel(this_name, this_score, "flat_10c").loc[ids, [f"p::{c}" for c in classes]].values
    p2 = sel(this_name, this_score, "s1_2c").loc[ids, "p::malignant"].values
    cutoff = float(frozen["p_malignant_cutoff"][f"{this_name}, {this_score}"]["cutoff"])
    whole = st.group_scores(y, P10, y2, p2, cutoff)
    checks["validation_scores_agree_with_S19"] = {
        "sensitivity_here": whole["sens"], "sensitivity_S19": vp["two"]["all"]["sens_at_cutoff"]["value"],
        "specificity_here": whole["spec"], "specificity_S19": vp["two"]["all"]["spec_at_cutoff"]["value"],
        "first_choice_accuracy_here": whole["top1"], "accuracy_S19": vp["ten"]["all"]["accuracy"]["value"],
        "first_three_here": whole["top3"], "first_three_S19": vp["ten"]["all"]["top3"]["value"]}
    c_ = checks["validation_scores_agree_with_S19"]
    if max(abs(c_["sensitivity_here"] - c_["sensitivity_S19"]), abs(c_["specificity_here"] - c_["specificity_S19"]),
           abs(c_["first_choice_accuracy_here"] - c_["accuracy_S19"]), abs(c_["first_three_here"] - c_["first_three_S19"])) > 6e-5:      # S19 stores four decimals
        raise SystemExit(f"the scores recomputed here differ from S19's: {c_}")

    def by_group(labels, order, mask):
        """Scores per group of validation images (labels[i] is the group of image i or None), within `mask`."""
        res = []
        for g in order:
            rows = np.where(mask & (labels == g))[0]
            r = st.scored_group(rows, y, P10, y2, p2, cutoff, groups, n_boot, rng, min_n)
            r = {k: (_iv(v) if isinstance(v, dict) else v) for k, v in r.items()}
            cells = []
            for k in range(K):
                rk = rows[y[rows] == k]
                cells.append({"n": int(len(rk)), "sens": float((np.argmax(P10[rk], 1) == k).mean()) if len(rk) >= min_n else None})
            res.append({"group": g} | r | {"per_subtype": cells})
        any_ = mask & np.isin(labels, order)
        ref = lambda m_: {k: (None if not np.isfinite(v) else round(float(v), 4)) for k, v in st.group_scores(y[m_], P10[m_], y2[m_], p2[m_], cutoff).items()} | {"n": int(m_.sum())}
        return {"groups": res, "ref_all": ref(mask), "ref_grouped": ref(any_), "n_grouped": int(any_.sum()), "n": int(mask.sum())}

    val = {"all": by_group(f_v, FITZ, np.ones(N, bool)), "derm": by_group(f_v, FITZ, derm_v)}
    vrows, srows = [], []
    for sub, name in (("all", "all image types"), ("derm", "dermoscopic images only")):
        for g in val[sub]["groups"]:
            row = {"images": name, "recorded_fitzpatrick_type": g["group"], "n": g["n"], "n_patients": g["n_patients"], "n_malignant": g["n_malignant"], "n_benign": g["n_benign"]}
            for k, nm in zip(METRICS, ["first_choice_accuracy", "first_three_accuracy", "sensitivity_at_frozen_cutoff", "specificity_at_frozen_cutoff", "auroc_benign_against_malignant"]):
                d = g[k] or {}
                row |= {nm: d.get("value"), nm + "_lo": d.get("lo"), nm + "_hi": d.get("hi")}
            vrows.append(row)
            for k in range(K):
                srows.append({"images": name, "recorded_fitzpatrick_type": g["group"], "subtype": classes[k], "n": g["per_subtype"][k]["n"],
                              "share_given_the_true_subtype_first": g["per_subtype"][k]["sens"]})
    pd.DataFrame(vrows).to_csv(out / "validation_by_type.csv", index=False)
    pd.DataFrame(srows).to_csv(out / "validation_subtype_by_type.csv", index=False)

    # ================================================================ what the archive holds per type (why C is false alarms only)
    arch = pd.read_csv(ARCHIVE / "archive_fitzpatrick.csv", dtype=str, keep_default_na=False)
    msk = arch.attribution.str.startswith("Memorial Sloan Kettering")
    arows = []
    for t in FITZ:
        a = arch[arch.fitzpatrick_skin_type == t]
        am = a[msk[a.index] & (a.diagnosis_1 == "Benign")]
        arows.append({"recorded_fitzpatrick_type": t, "images": len(a), "benign": int((a.diagnosis_1 == "Benign").sum()),
                      "indeterminate": int((a.diagnosis_1 == "Indeterminate").sum()), "malignant": int((a.diagnosis_1 == "Malignant").sum()),
                      "benign_without_finer_diagnosis": int(((a.diagnosis_1 == "Benign") & (a.diagnosis_3 == "")).sum()),
                      "of_the_benign_normal_skin_in_the_skin_type_collection": int((am.diagnosis_2 == "Benign - Other").sum()),
                      "patients": int(a.patient_id[a.patient_id != ""].nunique()),
                      "from_memorial_sloan_kettering": int(msk[a.index].sum()), "dermoscopic": int((a.image_type == "dermoscopic").sum())})
    pd.DataFrame(arows).to_csv(out / "archive_by_type.csv", index=False)
    dark = arch[arch.fitzpatrick_skin_type.isin(["IV", "V", "VI"])]
    archive = {"rows": arows, "n": len(arch), "dark_n": len(dark), "dark_malignant": int((dark.diagnosis_1 == "Malignant").sum()),
               "dark_indeterminate": int((dark.diagnosis_1 == "Indeterminate").sum()),
               "dark_patients": int(dark.patient_id[dark.patient_id != ""].nunique())}

    # ================================================================ C the stress test
    sman = pd.read_csv(ROOT / s.stress.root / "manifest.csv", dtype=str, keep_default_na=False)
    if set(sman.isic_id) & set(src.isic_id):
        raise SystemExit("a stress-test image is in the 10,000-image set")
    smd = pd.read_csv(ROOT / s.stress.root / "isic_metadata.csv", dtype=str, keep_default_na=False).set_index("isic_id")
    lab_les, lab_pat = set(meta.lesion_id) - {""}, (set(meta.patient_id) | set(src.patient_id)) - {""}
    checks["stress_images"] = {"n": len(sman), "in_the_10000_set_by_image": 0, "by_lesion": int(smd.lesion_id.isin(lab_les).sum()),
                               "by_patient": int(smd.patient_id.isin(lab_pat).sum()), "all_benign": bool((sman.label_2c == "benign").all()),
                               "one_image_per_lesion": bool(sman.lesion_id.is_unique), "patients": int(sman.patient_id.nunique())}
    strata = pd.read_csv(ROOT / s.stress.root / "stress_selection_strata.csv")
    strata.to_csv(out / "stress_selection.csv", index=False)
    sids = list(sman.isic_id)
    sgroup = sman.stress_group.values
    sderm = sman.image_type.eq("dermoscopic").values
    spat = np.array(["p:" + p for p in sman.patient_id.values], dtype=object)
    GR = ["type I or II (controls)", "type IV", "type V", "type VI"]
    darkm = np.isin(sgroup, GR[1:])
    dxp = json.loads((inputs["dxclusters"] / "payload.json").read_text())
    qids, qtext = dxp["questions"]["id"], dxp["questions"]["text"]
    q_tr = pd.read_parquet(inputs["embed"] / "questions.parquet")
    stress = {"groups": GR, "n": len(sman), "selection": json.loads(strata.to_json(orient="records")),
              "group_n": {g: int((sgroup == g).sum()) for g in GR}, "group_patients": {g: int(len(set(spat[sgroup == g]))) for g in GR},
              "group_derm": {g: int(((sgroup == g) & sderm).sum()) for g in GR}, "answerers": []}
    spec_rows, pred_rows, drv_rows, drv10_rows, asg_rows, cl_rows, ans_rows = [], [], [], [], [], [], []
    flip = lambda d: {"n": d["n"], "value": None if d.get("value") is None else round(1 - d["value"], 4),
                      "lo": None if d.get("hi") is None else round(1 - d["hi"], 4), "hi": None if d.get("lo") is None else round(1 - d["lo"], 4)}
    KINDS = (("all", "all kinds of image"), ("derm", "dermoscopic"), ("clin", "clinical"))
    for a in s.stress.answerers:
        va = next(v for v in cfg.valscore.answerers if str(v.name) == str(a.name) and str(v.source) == str(a.source))
        score = SOURCE_NAMES[str(a.source)]
        entry = {"name": str(a.name), "score": score, "mode": str(va.mode), "answered": _done(cfg, a.embed), "embed": None if a.embed is None else str(a.embed)}
        if not entry["answered"]:
            stress["answerers"].append(entry)
            continue
        ed = O / "embed" / str(a.embed)
        rd = inputs["ridge"] if str(va.ridge) == "this" else O / "ridge" / str(va.ridge)
        m2, m10 = joblib.load(rd / "final_models" / "s1_2c_all.joblib"), joblib.load(rd / "final_models" / "flat_10c_all.joblib")
        X = pd.read_parquet(ed / f"X_image_{a.source}.parquet")
        qs = pd.read_parquet(ed / "questions.parquet")
        if list(qs.question_id) != list(q_tr.question_id) or list(qs.question) != list(q_tr.question) or set(sids) - set(X.index):
            raise SystemExit(f"{a.name}: the stress-test answers do not line up with the training questions or images")
        X = X.loc[sids]
        pm = m2["model"].predict_proba(X[m2["all_question_ids"]].values.astype(float))[:, list(m2["classes"]).index("malignant")]
        Ps = m10["model"].predict_proba(X[m10["all_question_ids"]].values.astype(float))[:, [list(m10["classes"]).index(c) for c in classes]]
        cut = float(frozen["p_malignant_cutoff"][f"{a.name}, {score}"]["cutoff"])
        call = pm >= cut
        top = Ps.argmax(1)
        pv = sel(str(a.name), score, "s1_2c").reindex(ids)["p::malignant"].values
        benv = (y2 == 0) & np.isfinite(pv)
        # the benign validation images, as the reference: specificity at the same cutoff, by kind of image
        vspec = {}
        for kk, mm in (("all", benv), ("derm", benv & derm_v), ("clin", benv & ~derm_v)):
            vspec[kk] = flip(_iv(st.share_interval(pv[mm] >= cut, groups[mm], n_boot, rng)) | {"n": int(mm.sum())})
        entry |= {"cutoff": cut, "n": len(sids), "missing_values": int(X[m10["all_question_ids"]].isna().sum().sum()),
                  "val_benign": {"n": int(benv.sum()), "spec": vspec, "median_p": float(np.median(pv[benv])), "clinical_share": float((benv & ~derm_v).sum() / benv.sum())},
                  "by_group": []}
        spec_rows += [{"answering model": str(a.name), "group": "benign validation images", "images_of_kind": kn, "images": vspec[kk]["n"], "patients": int(len(set(groups[benv]))) if kk == "all" else None,
                       "specificity": vspec[kk]["value"], "lo": vspec[kk]["lo"], "hi": vspec[kk]["hi"], "false_alarm_rate": 1 - vspec[kk]["value"]} for kk, kn in KINDS]
        for g in GR + ["types IV to VI together"]:
            mg = darkm if g.startswith("types") else sgroup == g
            cell = {"group": g, "n": int(mg.sum()), "n_patients": int(len(set(spat[mg]))), "clinical_share": float((mg & ~sderm).sum() / mg.sum()), "spec": {}}
            for kk, mm in (("all", mg), ("derm", mg & sderm), ("clin", mg & ~sderm)):
                cell["spec"][kk] = flip(_iv(st.share_interval(call[mm], spat[mm], n_boot, rng)) | {"n": int(mm.sum())}) if mm.sum() >= min_n else {"n": int(mm.sum()), "value": None}
                cell["spec"][kk]["n_patients"] = int(len(set(spat[mm])))
            cell |= {"p": [round(float(v), 3) for v in pm[mg]], "derm": [bool(v) for v in sderm[mg]], "median_p": float(np.median(pm[mg])),
                     "assigned": [int((top[mg] == k).sum()) for k in range(K)],
                     "assigned_malignant": float(np.isin(top[mg], [k for k in range(K) if grp3l[k] == "malignant"]).mean()),
                     "assigned_indeterminate": float(np.isin(top[mg], [k for k in range(K) if grp3l[k] == "indeterminate"]).mean())}
            entry["by_group"].append(cell)
            spec_rows += [{"answering model": str(a.name), "group": g, "images_of_kind": kn, "images": cell["spec"][kk]["n"], "patients": cell["spec"][kk]["n_patients"],
                           "specificity": cell["spec"][kk].get("value"), "lo": cell["spec"][kk].get("lo"), "hi": cell["spec"][kk].get("hi"),
                           "false_alarm_rate": None if cell["spec"][kk].get("value") is None else 1 - cell["spec"][kk]["value"]} for kk, kn in KINDS]
            asg_rows.append({"answering model": str(a.name), "group": g, "images": cell["n"]} | {classes[k]: cell["assigned"][k] / cell["n"] for k in range(K)}
                            | {"any malignant subtype": cell["assigned_malignant"], "any indeterminate subtype": cell["assigned_indeterminate"]})

        def diff_of(ma, mb):
            """Specificity of the images ma minus that of mb, with an interval from resampling the patients of each."""
            ia, ib = np.where(ma)[0], np.where(mb)[0]
            ba, bb = vs.boot_indices(spat[ia], n_boot, rng), vs.boot_indices(spat[ib], n_boot, rng)
            return _iv(vs.interval([call[ib[j]].mean() - call[ia[i]].mean() for i, j in zip(ba, bb)], call[ib].mean() - call[ia].mean()))

        ctrl = sgroup == GR[0]
        entry["dark_minus_controls"] = diff_of(darkm, ctrl)
        entry["by_type_minus_controls"] = {g: {"all": diff_of(sgroup == g, ctrl), "derm": diff_of((sgroup == g) & sderm, ctrl & sderm)} for g in GR[1:]}
        pred_rows.append(pd.DataFrame({"answering model": str(a.name), "score": score, "image_id": sids, "group": sgroup, "recorded_fitzpatrick_type": sman.fitzpatrick_skin_type.values,
                                       "image_type": sman.image_type.values, "patient_id": sman.patient_id.values, "p_malignant": pm, "called_malignant": call,
                                       "subtype_assigned": [classes[k] for k in top]}))
        an = pd.read_parquet(ed / "answers.parquet", columns=["image_id", "question_id", "original", "p_yes"])
        an = an[an.original.astype(int) == 1].pivot(index="image_id", columns="question_id", values="p_yes").loc[sids, qids].values >= 0.5
        yd, yc = an[darkm].mean(0), an[~darkm].mean(0)
        sh = np.argsort(-np.abs(yd - yc))[:3]                # one sentence on the page: how the answers shift with skin type
        entry["answer_shift"] = [{"text": qtext[j], "yes_dark": float(yd[j]), "yes_controls": float(yc[j])} for j in sh]
        # ---- a check on answering, not a result about the model: do Sonnet's answers differ between the skin types at all?
        ac = s.stress.answer_check
        dabs = np.abs(yd - yc)
        big = [int(j) for j in np.argsort(-dabs)[:int(ac.n_largest)]]
        tone = [j for j in range(len(qids)) if re.search(str(ac.tone_pattern), qtext[j], re.I)]
        arow = lambda j: {"q": int(j), "text": qtext[j], "tone": j in tone, "largest": j in big, "yes": [float(an[sgroup == g, j].mean()) for g in GR],
                          "yes_dark": float(yd[j]), "yes_controls": float(yc[j]), "diff": float(yd[j] - yc[j])}
        dq = [j for j in range(len(qids)) if qtext[j].startswith(str(ac.direct_question))]
        if len(dq) != 1:
            raise SystemExit(f"{a.name}: expected one direct question on dark skin, found {len(dq)}")
        dj = dq[0]
        kind_cell = lambda mm: {"n": int(mm.sum()), "yes": float(an[mm, dj].mean()) if mm.sum() else None, "n_yes": int(an[mm, dj].sum())}
        entry["answer_check"] = {"threshold": 0.5, "n_questions": len(qids), "n_10_points_or_more": int((dabs >= 0.10).sum()), "n_under_2_points": int((dabs < 0.02).sum()),
                                 "largest": [arow(j) for j in big], "tone": [arow(j) for j in sorted(tone, key=lambda j: -dabs[j]) if j not in big],
                                 "direct": {"text": qtext[dj], "by_group": [{"group": g, "all": kind_cell(sgroup == g), "derm": kind_cell((sgroup == g) & sderm), "clin": kind_cell((sgroup == g) & ~sderm)} for g in GR]}}
        for j in np.argsort(-dabs):
            ans_rows.append({"answering model": str(a.name), "question_id": qids[j], "question": qtext[j], "worded_about_skin_tone": j in tone}
                            | {f"yes_rate_{g}": float(an[sgroup == g, j].mean()) for g in GR}
                            | {"yes_rate_types_IV_to_VI": float(yd[j]), "difference_from_controls": float(yd[j] - yc[j])}
                            | ({f"yes_rate_{g}_{kn}": (None if not mm.sum() else float(an[mm, j].mean())) for g in GR for kn, mm in (("dermoscopic", (sgroup == g) & sderm), ("clinical", (sgroup == g) & ~sderm))} if j == dj else {}))

        # ---- which answers drove the false alarms: coefficient x standardised score, compared WITHIN types IV to VI
        nl = int(s.stress.n_questions_listed)
        C2, b2, q2 = st.contributions(m2, X, "malignant")
        if set(q2) != set(qids):
            raise SystemExit(f"{a.name}: the reference model does not use the {len(qids)} questions of the clusters")
        C2 = C2[:, [q2.index(q) for q in qids]]
        gap = float(np.abs(1 / (1 + np.exp(-(b2 + C2.sum(1)))) - pm).max())
        if gap > 1e-6:
            raise SystemExit(f"{a.name}: the contributions do not add up to the model's own score (largest gap {gap:g})")
        w2 = m2["model"][-1].coef_[0][[q2.index(q) for q in qids]] * (1.0 if list(m2["classes"]).index("malignant") == 1 else -1.0)
        fa, ok = np.where(darkm & call)[0], np.where(darkm & ~call)[0]
        Sraw = X[qids].values.astype(float)                # the answer scores themselves, in the order of the questions

        def named(rows, w):
            return [r | {"text": qtext[r["q"]], "coef": float(w[r["q"]])} for r in rows]

        allq = named(st.contrast(C2, an, Sraw, fa, ok, spat, n_boot, rng), w2)
        entry["drivers"] = {"n_false_alarms": int(len(fa)), "n_cleared": int(len(ok)), "patients_false_alarms": int(len(set(spat[fa]))), "patients_cleared": int(len(set(spat[ok]))),
                            "by_difference": sorted(allq, key=lambda r: -r["diff"])[:nl], "by_contribution": sorted(allq, key=lambda r: -r["mean_a"])[:nl],
                            "against": sorted(allq, key=lambda r: r["mean_a"])[:nl // 2], "contributions_reproduce_the_score_max_gap": gap,
                            "listed_rarely_affirmed": int(sum(max(r["yes_a"], r["yes_b"]) < 0.05 for r in sorted(allq, key=lambda r: -r["diff"])[:nl]))}
        for r in sorted(allq, key=lambda r: -r["diff"]):
            drv_rows.append({"answering model": str(a.name), "question_id": qids[r["q"]], "question": r["text"], "coefficient_towards_malignant": r["coef"],
                             "mean_contribution_false_alarms": r["mean_a"], "mean_contribution_correctly_cleared": r["mean_b"], "difference": r["diff"], "difference_lo": r["lo"], "difference_hi": r["hi"],
                             "yes_rate_false_alarms": r["yes_a"], "yes_rate_correctly_cleared": r["yes_b"],
                             "mean_answer_score_false_alarms": r["score_a"], "mean_answer_score_correctly_cleared": r["score_b"]})
        # the same contrast for type VI dermoscopic images (the one group that stands out) against types IV and V dermoscopic
        v6, v45 = np.where((sgroup == GR[3]) & sderm)[0], np.where(np.isin(sgroup, GR[1:3]) & sderm)[0]
        entry["drivers_vi"] = {"n_a": int(len(v6)), "n_b": int(len(v45)), "rows": sorted(named(st.contrast(C2, an, Sraw, v6, v45, spat, n_boot, rng), w2), key=lambda r: -r["diff"])[:nl // 2]}
        # the ten-subtype model: for each non-benign subtype it names first on at least 20 of these benign images, what pushed towards it
        entry["drivers10"] = []
        C10all = {}
        for k in range(K):
            ik = np.where(darkm & (top == k))[0]
            if grp3l[k] == "benign" or len(ik) < 20:
                continue
            Ck, bk, qk = st.contributions(m10, X, classes[k])
            Ck = Ck[:, [qk.index(q) for q in qids]]
            wk = m10["model"][-1].coef_[list(m10["classes"]).index(classes[k])][[qk.index(q) for q in qids]]
            rest = np.where(darkm & (top != k))[0]
            rows = sorted(named(st.contrast(Ck, an, Sraw, ik, rest, spat, n_boot, rng), wk), key=lambda r: -r["diff"])
            entry["drivers10"].append({"subtype": classes[k], "k": k, "n_assigned": int(len(ik)), "n_other": int(len(rest)), "rows": rows[:nl // 2 + 2]})
            drv10_rows += [{"answering model": str(a.name), "subtype_named_first": classes[k], "question_id": qids[r["q"]], "question": r["text"], "coefficient_towards_the_subtype": r["coef"],
                            "mean_contribution_images_given_this_subtype": r["mean_a"], "mean_contribution_other_images": r["mean_b"], "difference": r["diff"], "difference_lo": r["lo"], "difference_hi": r["hi"],
                            "yes_rate_images_given_this_subtype": r["yes_a"], "yes_rate_other_images": r["yes_b"],
                            "mean_answer_score_images_given_this_subtype": r["score_a"], "mean_answer_score_other_images": r["score_b"]} for r in rows]
        if str(va.ridge) == "this":                       # the clusters are defined on this run's answers; kept as a table, not shown on the page
            main = dxp["cuts"][f"{dxp['meta']['r_main']:g}"]
            short = set(frozen["shortlist"]["clusters_on_training_shortlist"])
            for d in main["clusters"]:
                if d["no"] not in short:
                    continue
                mem, sg = np.array(d["members"]), np.array(d["signs"])
                aff = (np.where(sg > 0, an[:, mem], ~an[:, mem]).mean(1) > 0.5)
                cl_rows.append({"cluster": d["no"], "central_question": qtext[d["central"]], "named_after": classes[d["pres"]], "affirmed_types_IV_to_VI": float(aff[darkm].mean()),
                                "affirmed_controls": float(aff[~darkm].mean())} | {f"affirmed_{g}": float(aff[sgroup == g].mean()) for g in GR})
        stress["answerers"].append(entry)
        print(f"  stress test, {a.name}: specificity " + ", ".join(f"{c['group']} {100 * c['spec']['all']['value']:.0f}%" for c in entry["by_group"])
              + f"; benign validation images {100 * vspec['all']['value']:.0f}%; {len(fa)} false alarms and {len(ok)} cleared on types IV to VI", flush=True)
    pd.DataFrame(spec_rows).to_csv(out / "stress_specificity.csv", index=False)
    pd.DataFrame(asg_rows).to_csv(out / "stress_assigned_subtype.csv", index=False)
    (pd.concat(pred_rows) if pred_rows else pd.DataFrame()).to_csv(out / "stress_predictions.csv", index=False)
    pd.DataFrame(drv_rows).to_csv(out / "stress_drivers.csv", index=False)
    pd.DataFrame(drv10_rows).to_csv(out / "stress_drivers_subtype.csv", index=False)
    pd.DataFrame(ans_rows).to_csv(out / "stress_answers_by_type.csv", index=False)
    pd.DataFrame(cl_rows).to_csv(out / "stress_clusters.csv", index=False)

    # ---- Sonnet's own reading of skin tone (eight questions that feed no model) against the recorded type
    tq = s.stress.get("tone_questions")
    tq_rows = []
    if tq is not None and tq.embed is not None and _done(cfg, tq.embed):
        td = O / "embed" / str(tq.embed)
        tqs = pd.read_parquet(td / "questions.parquet")
        ta = pd.read_parquet(td / "answers.parquet", columns=["image_id", "question_id", "original", "p_yes"])
        ta = ta[ta.original.astype(int) == 1].pivot(index="image_id", columns="question_id", values="p_yes")
        if set(sids) - set(ta.index) or ta.loc[sids].isna().any().any():
            raise SystemExit("the skin tone questions are not answered for every stress-test image")
        ta = ta.loc[sids, list(tqs.question_id)]
        tyes = ta.values >= 0.5
        tnum_s = sman.fitzpatrick_skin_type.map({t: i + 1 for i, t in enumerate(FITZ)}).values.astype(float)
        lean = ta[str(tq.dark)].values - ta[str(tq.light)].values          # P(V-VI) minus P(I-II): higher is read as darker
        notlight = ta[str(tq.light)].values < 0.5
        jd = list(tqs.question_id).index(str(tq.dark))
        cellk = lambda v, mm: {"n": int(mm.sum()), "n_yes": int(v[mm].sum()), "yes": float(v[mm].mean()) if mm.sum() else None}
        stress["tone_questions"] = {
            "embed": str(tq.embed), "threshold": 0.5, "n": len(sids), "types_recorded": sorted(set(sman.fitzpatrick_skin_type), key=FITZ.index),
            "rows": [{"id": q, "text": t, "yes": [float(tyes[sgroup == g, j].mean()) for g in GR]} for j, (q, t) in enumerate(zip(tqs.question_id, tqs.question))],
            "rho": {"all": st.spearman(tnum_s, lean), "derm": st.spearman(tnum_s[sderm], lean[sderm]), "clin": st.spearman(tnum_s[~sderm], lean[~sderm])},
            "not_light": [{"group": g, "derm": cellk(notlight, (sgroup == g) & sderm), "clin": cellk(notlight, (sgroup == g) & ~sderm)} for g in GR],
            "dark": [{"group": g, "derm": cellk(tyes[:, jd], (sgroup == g) & sderm), "clin": cellk(tyes[:, jd], (sgroup == g) & ~sderm)} for g in GR]}
        for j, (q, t) in enumerate(zip(tqs.question_id, tqs.question)):
            tq_rows.append({"question_id": q, "question": t} | {f"yes_rate_{g}": float(tyes[sgroup == g, j].mean()) for g in GR}
                           | {f"yes_rate_{g}_{kn}": (float(tyes[mm, j].mean()) if mm.sum() else None) for g in GR for kn, mm in (("dermoscopic", (sgroup == g) & sderm), ("clinical", (sgroup == g) & ~sderm))})
        r_ = stress["tone_questions"]["rho"]
        print(f"  skin tone questions: rank correlation of the recorded type with P(V-VI) minus P(I-II) {r_['all']:.2f} (dermoscopic {r_['derm']:.2f}, clinical {r_['clin']:.2f})", flush=True)
    pd.DataFrame(tq_rows).to_csv(out / "stress_tone_questions.csv", index=False)

    # ================================================================ D the tone estimate
    p = s.ita
    tnum = {t: k + 1 for k, t in enumerate(FITZ)}
    jobs = int(p.n_jobs)
    est = lambda paths, iid: pd.DataFrame(Parallel(jobs)(delayed(st.estimate)(pa, i, p, int(cfg.seed)) for pa, i in zip(paths, iid)))
    # every labelled archive image outside the test split, from its 256-pixel thumbnail
    av = arch[~arch.isic_id.isin(test_ids)].copy()
    av["path"] = [ARCHIVE / "thumbs" / f"{i}.jpg" for i in av.isic_id]
    have = av.path.map(lambda q: q.exists())
    checks["tone_thumbnails"] = {"labelled_archive_images_outside_test": len(av), "thumbnails_on_disk": int(have.sum())}
    av = av[have]
    ea = est(av.path, av.isic_id).set_index("image_id")
    mskv = av.attribution.str.startswith("Memorial Sloan Kettering").values
    av["source"] = np.where(mskv & (av.diagnosis_2 == "Benign - Other").values, "skin-type collection, normal skin",
                            np.where(mskv & (av.diagnosis_2 == "").values & (av.diagnosis_1 == "Benign").values, "skin-type collection, lesions",
                                     np.where(av.isic_id.isin(set(ids_tr) | set(ids)).values, "10,000-image set (training and validation)", "other archive images")))
    av["kind"] = np.where(av.image_type == "dermoscopic", "dermoscopic", "clinical")
    av["type"] = av.fitzpatrick_skin_type.map(tnum).values
    for c in ("estimable", "ita", "ita_group", "L", "b", "usable_share", "why_not"):
        av[c] = ea[c].reindex(av.isic_id).values
    av["estimable"] = av.estimable.fillna(False).astype(bool)
    av[["isic_id", "source", "kind", "image_type", "attribution", "fitzpatrick_skin_type", "estimable", "why_not", "usable_share", "L", "b", "ita", "ita_group"]].to_csv(out / "tone_estimates.csv", index=False)
    trows = []

    def tone_row(label, kind, d):
        e = d[d.estimable]
        per = []
        for t in FITZ:
            v = e.ita[e.fitzpatrick_skin_type == t].values
            shown = np.sort(np.random.default_rng(int(cfg.seed)).choice(v, size=min(len(v), int(p.n_points_shown)), replace=False)) if len(v) else v
            per.append({"type": t, "n": int(len(v)), "q25": None if len(v) < 5 else float(np.quantile(v, .25)), "median": None if len(v) < 5 else float(np.median(v)),
                        "q75": None if len(v) < 5 else float(np.quantile(v, .75)), "pts": [round(float(x), 1) for x in shown]})
        rho = -st.spearman(e.ita, e.type)
        return {"source": label, "kind": kind, "n": int(len(d)), "n_estimable": int(len(e)), "not_estimable_share": float(1 - d.estimable.mean()) if len(d) else None,
                "types_present": [t for t in FITZ if (e.fitzpatrick_skin_type == t).sum() >= 5], "rho": None if not np.isfinite(rho) else float(rho), "per_type": per}

    SRC = ["all labelled images", "skin-type collection, normal skin", "skin-type collection, lesions", "other archive images", "10,000-image set (training and validation)"]
    for label in SRC:
        for kind in ("dermoscopic", "clinical"):
            d = av[(av.kind == kind) & ((av.source == label) | (label == SRC[0]))]
            if len(d):
                trows.append(tone_row(label, kind, d))
    pd.DataFrame([{k: v for k, v in r.items() if k != "per_type"} | {f"median_ITA_type_{q['type']}": q["median"] for q in r["per_type"]}
                  | {f"n_type_{q['type']}": q["n"] for q in r["per_type"]} for r in trows]).to_csv(out / "tone_validation.csv", index=False)
    # the same images from the full files: does the thumbnail give the same estimate?
    lab_l = [i for i, f_ in zip(ids_tr + ids, np.concatenate([f_tr, f_v])) if f_ != NR]
    paths = src.set_index("isic_id").file.reindex(lab_l).map(lambda f_: ROOT / cfg.data.root / f_)
    el = est(paths.values, lab_l).set_index("image_id")
    both = el.join(ea[["ita", "estimable"]], rsuffix="_thumb").dropna(subset=["ita", "ita_thumb"])
    both = both[both.estimable.astype(bool) & both.estimable_thumb.astype(bool)]
    checks["tone_thumbnail_against_full_file"] = {"images": int(len(both)), "rank_correlation": st.spearman(both.ita, both.ita_thumb),
                                                  "median_absolute_difference_degrees": float((both.ita - both.ita_thumb).abs().median())}
    get = lambda label, kind: next((r for r in trows if r["source"] == label and r["kind"] == kind), None)
    need = float(p.apply_min_rho)
    tested = [get(SRC[0], "dermoscopic"), get(SRC[0], "clinical"), get(SRC[-1], "dermoscopic"), get(SRC[-1], "clinical")]
    applied = all(r is not None and r["rho"] is not None and r["rho"] >= need for r in tested)
    decision = {"applied": bool(applied), "threshold": need,
                "tested": [{"source": r["source"], "kind": r["kind"], "rho": r["rho"], "n": r["n_estimable"]} for r in tested if r is not None]}
    # examples with the band and the kept pixels marked (stress-test images, full files; fixed choice: first by id)
    ex = []
    spath = lambda i: ROOT / s.stress.root / "images" / f"{i}.jpg"
    want = [("I", True), ("II", False), ("IV", True), ("IV", False), ("V", True), ("VI", True), ("VI", False)]
    for t, dm in want[:int(p.n_examples)]:
        c = sman[(sman.fitzpatrick_skin_type == t) & (sman.image_type.eq("dermoscopic") == dm)].sort_values("isic_id")
        if len(c):
            i = c.isic_id.iloc[0]
            r = st.estimate(spath(i), i, p, int(cfg.seed), keep_overlay=True)
            ex.append({"id": i, "type": t, "kind": "dermoscopic" if dm else "clinical", "ita": r.get("ita"), "group": r.get("ita_group"), "estimable": bool(r.get("estimable")),
                       "why_not": r.get("why_not"), "usable_share": r.get("usable_share"), "overlay": r.get("overlay")})
    bad = el[~el.estimable.astype(bool)].sort_index()
    if len(bad) and len(ex) < int(p.n_examples):
        i = bad.index[0]
        r = st.estimate(paths[i], i, p, int(cfg.seed), keep_overlay=True)
        if r.get("overlay"):
            ex.append({"id": i, "type": meta.fitzpatrick_skin_type[i], "kind": "dermoscopic" if meta.image_type[i] == "dermoscopic" else "clinical", "ita": r.get("ita"),
                       "group": r.get("ita_group"), "estimable": False, "why_not": r.get("why_not"), "usable_share": r.get("usable_share"), "overlay": r.get("overlay")})
    tone = {"params": {k: (list(v) if hasattr(v, "__iter__") and not isinstance(v, str) else v) for k, v in dict(p).items()}, "groups": [g for g, _ in st.ITA_GROUPS],
            "bounds": [None if not np.isfinite(b) else b for _, b in st.ITA_GROUPS], "validation": trows, "decision": decision, "examples": ex,
            "n_validated": int(len(av)), "check": checks["tone_thumbnail_against_full_file"]}
    if applied:
        allp = src.set_index("isic_id").file.reindex(ids_tr + ids).map(lambda f_: ROOT / cfg.data.root / f_)
        e_all = est(allp.values, ids_tr + ids).set_index("image_id")
        gname = np.where(e_all.estimable.astype(bool), e_all.ita_group, "not estimable")
        g_tr, g_v = gname[:len(ids_tr)], gname[len(ids_tr):]
        order = tone["groups"]
        tone["composition"] = {"training": {g: int((g_tr == g).sum()) for g in order + ["not estimable"]}, "validation": {g: int((g_v == g).sum()) for g in order + ["not estimable"]}}
        tone["val"] = {"all": by_group(g_v, order, np.ones(N, bool)), "derm": by_group(g_v, order, derm_v)}
        e_all.assign(split=["training"] * len(ids_tr) + ["validation"] * N).drop(columns=["overlay"], errors="ignore").to_csv(out / "tone_estimates_10000_set.csv")
    print(f"  tone estimate: {len(av)} labelled images; applied to the unlabelled images: {applied} "
          + "; ".join(f"{r['source']}, {r['kind']}: {r['rho']:.2f}" for r in tested if r is not None and r["rho"] is not None), flush=True)

    # ================================================================ payload, checks, summary
    payload = {"meta": {"min_n": min_n, "n_boot": n_boot, "types": FITZ, "not_recorded": NR, "cutoff": cutoff, "subtypes": classes, "groups3": grp3l,
                        "answering_model": this_name, "score": this_score, "n_training": len(ids_tr), "n_validation": N, "stage_hash": ctx.stage_hashes.get("skintone")},
               "comp": comp, "val": val, "archive": archive, "stress": stress, "tone": tone, "checks": checks}
    (out / "payload.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=float))
    (out / "checks.json").write_text(json.dumps(checks, indent=2, default=float))
    write_summary(out, payload)
    son = next((a for a in stress["answerers"] if a["answered"] and a["name"] == this_name), None)
    sp = lambda a, g: next(c for c in a["by_group"] if c["group"] == g)["spec"]["all"]["value"]
    km = f"recorded type on {comp['validation']['n_recorded']} of {N} validation images; "
    km += (f"specificity on 397 benign archive images (Sonnet): types IV to VI {100 * sp(son, 'types IV to VI together'):.0f}%, controls {100 * sp(son, GR[0]):.0f}%, "
           f"benign validation images {100 * son['val_benign']['spec']['all']['value']:.0f}%; " if son else "stress test not answered by Sonnet; ")
    km += f"tone estimate {'applied' if applied else 'not applied'}"
    return {"n_validation_with_type": comp["validation"]["n_recorded"], "stress_images": len(sman), "stress_answered_by": [a["name"] for a in stress["answerers"] if a["answered"]],
            "sonnet_answered_stress": son is not None, "tone_estimate_applied": bool(applied), "key_metric": km}


def write_summary(out, p):
    m, comp, val, st_, tone, ch = p["meta"], p["comp"], p["val"], p["stress"], p["tone"], p["checks"]
    T = m["types"]
    pc = lambda v, d=0: "n/a" if v is None else f"{100 * v:.{d}f}%"
    f = lambda v, d=2: "n/a" if v is None else f"{v:.{d}f}"
    iv = lambda d, fmt=pc: "count only" if not d or d.get("value") is None else f"{fmt(d['value'])} ({fmt(d['lo'])} to {fmt(d['hi'])})"
    L = ["# S21 Skintone: case study 1, performance of the frozen models by skin tone", "",
         "Post hoc on the models, cutoff and clusters fixed on the training images and scored on 2026-12-03 (S19). Nothing is refitted or retuned, "
         "and no image of the test split is read. The ISIC metadata has no race, ethnicity or Monk skin tone; the only such field is the Fitzpatrick skin type.", "",
         "## Checks that the analysis did what it should", "",
         f"- The scores recomputed here from S19's predictions equal S19's on all validation images (sensitivity {pc(ch['validation_scores_agree_with_S19']['sensitivity_here'], 1)}, "
         f"specificity {pc(ch['validation_scores_agree_with_S19']['specificity_here'], 1)}); the stage stops if they differ.",
         "- The manifests read hold the training and validation splits only; the stage stops if a test image reaches it.",
         f"- Stress-test images: {ch['stress_images']['n']}, none in the 10,000-image set by image; {ch['stress_images']['by_lesion']} by lesion, {ch['stress_images']['by_patient']} by patient; "
         f"all benign: {'yes' if ch['stress_images']['all_benign'] else 'NO'}; one image per lesion: {'yes' if ch['stress_images']['one_image_per_lesion'] else 'NO'}; {ch['stress_images']['patients']} patients.",
         f"- Tone estimate from the thumbnail against the full file, on {ch['tone_thumbnail_against_full_file']['images']} images of the 10,000-image set: rank correlation "
         f"{f(ch['tone_thumbnail_against_full_file']['rank_correlation'])}, median absolute difference {f(ch['tone_thumbnail_against_full_file']['median_absolute_difference_degrees'], 1)} degrees.", "",
         "## A. Composition", "",
         "| split | images | " + " | ".join(T) + " | not recorded |", "|---|---|" + "---|" * (len(T) + 1)]
    for sp in ("training", "validation"):
        c = comp[sp]
        L.append(f"| {sp} | {c['n']} | " + " | ".join(f"{c['counts'][t]} ({pc(c['counts'][t] / c['n'], 1)})" for t in T) + f" | {c['counts'][m['not_recorded']]} ({pc(c['counts'][m['not_recorded']] / c['n'])}) |")
    cv = comp["validation"]
    L += ["", f"The recorded types of the validation images come from {len(cv['institutions_recorded'])} institutions ("
          + ", ".join(f"{k} {v}" for k, v in cv["institutions_recorded"].items()) + ") and are " + ", ".join(f"{k} {v}" for k, v in cv["image_type_recorded"].items())
          + f"; of all validation images, " + ", ".join(f"{k} {v}" for k, v in cv["image_type_all"].items()) + ". The images with a type are therefore not a sample of the set.", "",
          "## B. Validation by recorded type", "",
          f"A score is printed where its count is at least {m['min_n']} (sensitivity: malignant images; specificity: benign images; AUROC: both), with a 95% bootstrap interval over patients; otherwise the count only.", ""]
    for sub, name in (("all", "All image types"), ("derm", "Dermoscopic images only")):
        v = val[sub]
        L += [f"**{name}.** Over all {v['n']} validation images: first choice {pc(v['ref_all']['top1'])}, first three {pc(v['ref_all']['top3'])}, sensitivity {pc(v['ref_all']['sens'])}, "
              f"specificity {pc(v['ref_all']['spec'])}, AUROC {f(v['ref_all']['auroc'], 3)}. Over the {v['n_grouped']} with a recorded type: {pc(v['ref_grouped']['top1'])}, {pc(v['ref_grouped']['top3'])}, "
              f"{pc(v['ref_grouped']['sens'])}, {pc(v['ref_grouped']['spec'])}, {f(v['ref_grouped']['auroc'], 3)}.", "",
              "| type | images (malignant, benign) | first choice correct | true subtype in first three | sensitivity | specificity | AUROC |", "|---|---|---|---|---|---|---|"]
        for g in v["groups"]:
            L.append(f"| {g['group']} | {g['n']} ({g['n_malignant']}, {g['n_benign']}) | {iv(g['top1'])} | {iv(g['top3'])} | {iv(g['sens'])} | {iv(g['spec'])} | {iv(g['auroc'], lambda x: f(x, 3))} |")
        L.append("")
    a_ = p["archive"]
    L += ["## What the ISIC Archive holds per recorded type", "",
          "| type | images | benign | indeterminate | malignant | patients | from Memorial Sloan Kettering | of the benign, normal skin |", "|---|---|---|---|---|---|---|---|"]
    for r in a_["rows"]:
        L.append(f"| {r['recorded_fitzpatrick_type']} | {r['images']} | {r['benign']} | {r['indeterminate']} | {r['malignant']} | {r['patients']} | {r['from_memorial_sloan_kettering']} | {r['of_the_benign_normal_skin_in_the_skin_type_collection']} |")
    L += ["", f"Of the {a_['dark_n']} archive images of type IV to VI, {a_['dark_malignant']} are malignant and {a_['dark_indeterminate']} indeterminate, from {a_['dark_patients']} patients in all. "
          "The archive cannot support a sensitivity estimate, or retraining, on dark skin.", "",
          "## C. Specificity on benign lesions of darker skin (397 archive images, all benign)", "",
          f"{st_['n']} benign lesion images outside the 10,000-image set: " + ", ".join(f"{g} {st_['group_n'][g]} ({st_['group_patients'][g]} patients)" for g in st_["groups"]) + ". "
          "All are benign, so specificity (the share of benign lesions correctly cleared at the frozen cutoff) is the only measure available: recall is undefined and precision is 0 by construction. "
          "It says nothing about missed cancers on dark skin.", ""]
    for a in st_["answerers"]:
        if not a["answered"]:
            L += [f"**{a['name']}, {a['score']}: not answered.**", ""]
            continue
        vb = a["val_benign"]
        cell3 = lambda sp: " | ".join(f"{iv(sp[k])} of {sp[k]['n']}" for k in ("all", "derm", "clin"))
        L += [f"**{a['name']}, {a['score']}** (cutoff {a['cutoff']:.3f}).", "",
              "| group | images (patients) | clinical photographs | specificity, all kinds of image | dermoscopic | clinical |", "|---|---|---|---|---|---|",
              f"| benign validation images | {vb['n']} | {pc(vb['clinical_share'])} | {cell3(vb['spec'])} |"]
        for c in a["by_group"]:
            L.append(f"| {c['group']} | {c['n']} ({c['n_patients']}) | {pc(c['clinical_share'])} | {cell3(c['spec'])} |")
        d = a["dark_minus_controls"]
        v6 = a["by_type_minus_controls"]["type VI"]["derm"]
        L += ["", f"Specificity on types IV to VI minus controls: {100 * d['value']:+.0f} points ({100 * d['lo']:+.0f} to {100 * d['hi']:+.0f}), resampling patients in both groups. "
              f"Type VI dermoscopic minus control dermoscopic: {100 * v6['value']:+.0f} points ({100 * v6['lo']:+.0f} to {100 * v6['hi']:+.0f}).", "",
              "Subtype the ten-subtype model names first (share of the group's images; no finer diagnosis exists, so there is no true subtype to compare with):", "",
              "| group | " + " | ".join(m["subtypes"]) + " |", "|---|" + "---|" * len(m["subtypes"])]
        for c in a["by_group"]:
            L.append(f"| {c['group']} | " + " | ".join(pc(v / c["n"]) for v in c["assigned"]) + " |")
        dr = a["drivers"]
        L += ["", f"Which answers drove the false alarms, within types IV to VI: {dr['n_false_alarms']} images called malignant against {dr['n_cleared']} correctly cleared. "
              "A question's contribution is its frozen coefficient times its standardised answer score; positive pushes towards malignant.", "",
              "| question | mean contribution, false alarms | correctly cleared | difference (95% interval) | affirmed on, false alarms | cleared | mean answer score, false alarms | cleared |", "|---|---|---|---|---|---|---|---|"]
        for r in dr["by_difference"]:
            L.append(f"| {r['text']} | {r['mean_a']:+.3f} | {r['mean_b']:+.3f} | {r['diff']:+.3f} ({r['lo']:+.3f} to {r['hi']:+.3f}) | {pc(r['yes_a'])} | {pc(r['yes_b'])} | {r['score_a']:+.2f} | {r['score_b']:+.2f} |")
        L += ["", f"{dr['listed_rarely_affirmed']} of these {len(dr['by_difference'])} questions are affirmed on fewer than 5% of the images in both groups: they act through a less confident \"no\" (an answer score nearer zero), not through a \"yes\"."]
        L += ["", "Evidence against malignant among the same false alarms (most negative mean contribution): "
              + "; ".join(f"{r['text']} ({r['mean_a']:+.3f}; affirmed on {pc(r['yes_a'])})" for r in dr["against"]) + ".", ""]
        for t in a["drivers10"]:
            L += [f"Ten-subtype model, {t['subtype']} named first on {t['n_assigned']} of the {t['n_assigned'] + t['n_other']} images of types IV to VI; what pushed towards it: "
                  + "; ".join(f"{r['text']} ({r['diff']:+.3f}; affirmed on {pc(r['yes_a'])} against {pc(r['yes_b'])})" for r in t["rows"][:6]) + ".", ""]
        dv = a["drivers_vi"]
        L += [f"Type VI dermoscopic ({dv['n_a']} images) against types IV and V dermoscopic ({dv['n_b']}): " + "; ".join(f"{r['text']} ({r['diff']:+.3f}; affirmed on {pc(r['yes_a'])} against {pc(r['yes_b'])})" for r in dv["rows"]) + ".", ""]
    L += ["## D. Tone estimated from the image", "",
          "Individual typology angle (ITA) from a border band of the image, after masking vignette, glare, ink and hair and removing outliers. "
          "Agreement is the rank correlation between the recorded type and darkness (minus ITA); 1 would be perfect order.", "",
          "| labelled images | image type | images | not estimable | types present | rank correlation | median ITA by type |", "|---|---|---|---|---|---|---|"]
    for r in tone["validation"]:
        L.append(f"| {r['source']} | {r['kind']} | {r['n']} | {pc(r['not_estimable_share'])} | {', '.join(r['types_present'])} | {f(r['rho'])} | "
                 + ", ".join(f"{q['type']} {q['median']:.0f}" for q in r["per_type"] if q["median"] is not None) + " |")
    d = tone["decision"]
    L += ["", f"Rule set in the config: the estimate is applied to the unlabelled images only if the rank correlation is at least {d['threshold']:g} on all labelled images and on the "
          "labelled images of the 10,000-image set, dermoscopic and clinical separately. " + "; ".join(f"{t['source']}, {t['kind']}: {f(t['rho'])}" for t in d["tested"])
          + f". Applied: {'yes' if d['applied'] else 'no'}.", "",
          "## Files", "", "- composition.csv; composition_by_subtype.csv; validation_by_type.csv; validation_subtype_by_type.csv; archive_by_type.csv; stress_selection.csv; "
          "stress_specificity.csv; stress_assigned_subtype.csv; stress_drivers.csv; stress_drivers_subtype.csv; stress_answers_by_type.csv; stress_tone_questions.csv; stress_predictions.csv; stress_clusters.csv; tone_validation.csv; tone_estimates.csv; checks.json."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
