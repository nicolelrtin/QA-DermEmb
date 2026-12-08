"""S22 DDI: the frozen models of a local answering model on Stanford's Diverse Dermatology Images, by skin tone group.

The set (656 biopsy-confirmed clinical photographs; skin tone groups Fitzpatrick I to II, III to IV, V to VI; benign or
malignant; a disease name) is the one place where missed cancers on dark skin can be measured: the ISIC Archive has
almost no malignant lesion of type IV to VI. Post hoc, like S21: the benign-against-malignant model, its cutoff and the
ten-subtype model are those frozen on the training images of the 10,000-image set; nothing is refitted or retuned.

The set is restricted (data.restricted, D6_ddi). Its use agreement forbids passing any portion on, so the stage keeps
two kinds of output apart:

  in its own output folder, outside the repository (paths.out_root of D6_ddi)
      predictions.csv                one row per image: skin tone group, label, disease, mapped subtype, P(malignant),
                                     the call at the frozen cutoff, the first three subtypes named
      disease_mapping_applied.csv    every disease name of the set, its number of images, the subtype it was mapped to
      release/                       a copy of what was written into the repository
  in the repository, ddi.release_dir/<answerer id>/ : aggregate tables only, counts below ddi.min_count written "<5"
      by_skin_tone.csv               sensitivity and specificity at the frozen cutoff and AUROC per skin tone group, with
                                     95% intervals (bootstrap over images), the difference V to VI minus I to II, and as
                                     reference the same frozen model on our own validation images (all, and clinical
                                     photographs only, since every image of the Stanford set is a clinical photograph)
      malignant_kinds.csv            sensitivity for melanoma, basal cell carcinoma, squamous cell carcinoma and the
                                     malignant diseases outside the ten subtypes, overall and per skin tone group
      ten_subtypes.csv               among the images whose disease maps to one of the ten subtypes: first-choice and
                                     first-three accuracy per skin tone group and per subtype
      questions_by_skin_tone.csv     per question: how often it is affirmed and its mean contribution towards malignant
                                     (frozen coefficient x standardised answer), per skin tone group, for benign and for
                                     malignant images
      checks.json, summary.md

A score is written only where the count it rests on reaches ddi.min_n. The mapping of disease names to subtypes
(ddi.mapping) was written without sight of the set and is provisional until the dermatologist has read
disease_mapping_applied.csv. One run of the stage is one answering model (ddi.answerers, by answerer.id).
"""
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import ROOT, file_hash
from ..models import ddi as dd
from ..models import skintone as st
from .s6_classify import SOURCE_NAMES

UPSTREAM = ["manifest", "embed"]
VERSION = 1

KINDS = [("melanoma", "malignant melanocytic"), ("basal cell carcinoma", "malignant adnexal follicular"),
         ("squamous cell carcinoma", "malignant epidermal"), ("malignant, of a kind outside the ten subtypes", "")]


def _answerer(cfg):
    a = cfg.ddi.answerers.get(str(cfg.answerer.id))
    if a is None:
        raise SystemExit(f"No frozen models listed for {cfg.answerer.id} in ddi.answerers")
    return a


def key(cfg, ctx) -> dict:
    d, a = cfg.ddi, _answerer(cfg)
    fm = ROOT / d.frozen_root / "ridge" / str(a.ridge) / "final_models"
    return {"ddi": d, "seed": cfg.seed, "mapping": file_hash(ROOT / d.mapping), "frozen_spec": file_hash(ROOT / d.frozen_spec),
            "models": [file_hash(fm / f) for f in ("s1_2c_all.joblib", "flat_10c_all.joblib")]}


def run(cfg, out, inputs, ctx) -> dict:
    with pd.option_context("future.infer_string", False):
        return _run(cfg, out, inputs, ctx)


def _run(cfg, out, inputs, ctx) -> dict:
    import joblib

    d = cfg.ddi
    if not cfg.data.get("restricted"):
        raise SystemExit("The stage ddi runs on the restricted Stanford set only (data config D6_ddi)")
    if Path(out).resolve().is_relative_to(ROOT):
        raise SystemExit("The stage's output folder lies inside the repository; paths.out_root must lie outside it")
    a = _answerer(cfg)
    name, source = str(a.name), str(a.source)
    score = SOURCE_NAMES[source]
    min_n, min_count, n_boot = int(d.min_n), int(d.min_count), int(d.n_boot)
    rng = np.random.default_rng(cfg.seed)
    mk = lambda n: dd.mask(n, min_count)

    # ---------------------------------------------------------------- the images, their answers, the frozen models
    man = pd.read_parquet(inputs["manifest"] / "manifest.parquet")
    ids = list(man.image_id)
    src = pd.read_csv(Path(ROOT / cfg.data.root) / cfg.data.manifest, dtype=str, keep_default_na=False).set_index(cfg.data.id_column)
    tone_names = {str(k): str(v) for k, v in d.tone_groups.items()}
    tone = src.skin_tone.reindex(ids).map(tone_names).values
    disease = src.disease.reindex(ids).values
    if pd.isna(tone).any():
        raise SystemExit("An image has no skin tone group among ddi.tone_groups")
    y2 = man.label.values.astype(int)
    if not set(y2) <= {0, 1}:
        raise SystemExit("Every image of the set should be benign or malignant")
    GROUPS = list(tone_names.values())

    rd = ROOT / d.frozen_root / "ridge" / str(a.ridge)
    m2, m10 = joblib.load(rd / "final_models" / "s1_2c_all.joblib"), joblib.load(rd / "final_models" / "flat_10c_all.joblib")
    classes = list(m10["classes"])
    frozen = json.loads((ROOT / d.frozen_spec).read_text())
    cutoff = float(frozen["p_malignant_cutoff"][f"{name}, {score}"]["cutoff"])
    X = pd.read_parquet(inputs["embed"] / f"X_image_{source}.parquet")
    need = list(dict.fromkeys(list(m2["all_question_ids"]) + list(m10["all_question_ids"])))
    if set(ids) - set(X.index) or set(need) - set(X.columns):
        raise SystemExit("The answers do not cover every image and every question of the frozen models")
    X = X.loc[ids]
    n_missing = int(X[need].isna().sum().sum())
    if n_missing:
        raise SystemExit(f"{n_missing} answers are missing")
    qs = pd.read_parquet(inputs["embed"] / "questions.parquet").set_index("question_id").question
    up = json.loads((rd / "stage_meta.json").read_text())["upstream"].get("embed")
    tq_file = ROOT / d.frozen_root / "embed" / str(up) / "questions.parquet"
    same_wording = None
    if tq_file.exists():
        tq = pd.read_parquet(tq_file).set_index("question_id").question
        same_wording = bool(all(q in tq.index and qs[q] == tq[q] for q in need))
        if not same_wording:
            raise SystemExit("The questions asked here are not worded as on the training images")

    pm = m2["model"].predict_proba(X[m2["all_question_ids"]].values.astype(float))[:, list(m2["classes"]).index("malignant")]
    P10 = m10["model"].predict_proba(X[m10["all_question_ids"]].values.astype(float))
    call = pm >= cutoff
    order = np.argsort(-P10, 1)

    # ---------------------------------------------------------------- disease names to the ten subtypes
    mapping = dd.load_mapping(ROOT / d.mapping)
    sub = np.array([dd.map_disease(x, mapping) for x in disease], dtype=object)
    unknown = sorted(set(sub) - set(classes) - {""})
    if unknown:
        raise SystemExit(f"{d.mapping} names subtypes the model does not have: {unknown}")
    # a mapped subtype has to agree with the set's own benign or malignant label; where it does not, the image is left unmapped
    sub_mal = np.array([s.startswith("malignant") for s in sub])
    sub_ben = np.array([bool(s) and not s.startswith("malignant") and not s.startswith("indeterminate") for s in sub])
    conflict = (sub_mal & (y2 == 0)) | (sub_ben & (y2 == 1))
    y = np.array([classes.index(s) if s and not c else -1 for s, c in zip(sub, conflict)])
    mapped = y >= 0
    dm = pd.DataFrame({"disease": disease, "subtype": sub, "label": np.where(y2 == 1, "malignant", "benign"), "conflict": conflict})
    dm = dm.groupby(["disease", "label", "subtype"], as_index=False).agg(images=("conflict", "size"), label_conflicts=("conflict", "sum"))
    dm.sort_values(["subtype", "images"], ascending=[True, False]).to_csv(out / "disease_mapping_applied.csv", index=False)
    pd.DataFrame({"image_id": ids, "skin_tone": tone, "label": np.where(y2 == 1, "malignant", "benign"), "disease": disease,
                  "mapped_subtype": np.where(mapped, sub, ""), "p_malignant": pm, "called_malignant": call,
                  **{f"choice_{k + 1}": [classes[j] for j in order[:, k]] for k in range(3)}}).to_csv(out / "predictions.csv", index=False)

    rows_of = {g: np.where(tone == g)[0] for g in GROUPS} | {"all": np.arange(len(ids))}
    ALL = GROUPS + ["all"]
    label = lambda g: "all skin tone groups" if g == "all" else f"Fitzpatrick {g}"

    # ---------------------------------------------------------------- 1. benign against malignant per skin tone group
    two, raw = {}, {}
    for g in ALL:
        two[g], raw[g] = dd.scored(rows_of[g], y, P10, y2, pm, cutoff, n_boot, rng, min_n, metrics=("sens", "spec", "auroc"))
    lo_g, hi_g = GROUPS[0], GROUPS[-1]
    diff = {k: dd.difference(two[hi_g], raw[hi_g], two[lo_g], raw[lo_g], k) for k in ("sens", "spec", "auroc")}
    t1 = [{"images": f"Stanford set, {label(g)}", "n": mk(two[g]["n"]), "malignant": mk(two[g]["n_malignant"]), "benign": mk(two[g]["n_benign"]),
           **dd.flat("sensitivity", two[g]["sens"]), **dd.flat("specificity", two[g]["spec"]), **dd.flat("auroc", two[g]["auroc"])} for g in ALL]
    t1.append({"images": f"difference, {hi_g} minus {lo_g}", "n": None, "malignant": None, "benign": None,
               **dd.flat("sensitivity", diff["sens"]), **dd.flat("specificity", diff["spec"]), **dd.flat("auroc", diff["auroc"])})
    # reference: the same frozen model on our own validation images, all of them and the clinical photographs alone
    ref = {}
    vp = pd.read_parquet(ROOT / d.validation_predictions)
    vp = vp[(vp.answering_model == name) & (vp.score == score) & (vp.task == "s1_2c") & (vp.set == "all")].set_index("image_id")
    vm = pd.read_csv(ROOT / d.validation_manifest, dtype=str, keep_default_na=False).set_index("isic_id").reindex(vp.index)
    vy = vm.label_2c.map({"malignant": 1, "benign": 0}).fillna(-1).astype(int).values
    vclin = vm.image_type.str.lower().str.startswith("clinical").values
    dummy = np.zeros((len(vp), 3))
    for k, nm_, msk in (("validation_all", "our validation images, every kind of image", vy >= 0), ("validation_clinical", "our validation images, clinical photographs only", (vy >= 0) & vclin)):
        r = np.where(msk)[0]
        ref[k], _ = dd.scored(r, np.zeros(len(vp), int), dummy, vy, vp["p::malignant"].values, cutoff, n_boot, rng, min_n, metrics=("sens", "spec", "auroc"))
        t1.append({"images": nm_, "n": ref[k]["n"], "malignant": ref[k]["n_malignant"], "benign": ref[k]["n_benign"],
                   **dd.flat("sensitivity", ref[k]["sens"]), **dd.flat("specificity", ref[k]["spec"]), **dd.flat("auroc", ref[k]["auroc"])})
    t1 = pd.DataFrame(t1)

    # ---------------------------------------------------------------- 2. sensitivity by kind of malignant lesion
    t2 = []
    for kind, subtype in KINDS:
        km = (y2 == 1) & ((y == classes.index(subtype)) if subtype else ~mapped)
        for g in ["all"] + GROUPS:
            r = np.intersect1d(rows_of[g], np.where(km)[0])
            s, _ = dd.scored(r, y, P10, y2, pm, cutoff, n_boot, rng, min_n, metrics=("sens",))
            t2.append({"malignant lesions": kind, "skin tone group": label(g), "n": mk(len(r)), **dd.flat("sensitivity", s["sens"])})
    t2 = pd.DataFrame(t2)

    # ---------------------------------------------------------------- 3. the ten-subtype model on the images that map to a subtype
    t3, ten = [], {}
    for g in ALL:
        r = np.intersect1d(rows_of[g], np.where(mapped)[0])
        ten[g], _ = dd.scored(r, y, P10, y2, pm, cutoff, n_boot, rng, min_n, metrics=("top1", "top3"))
        t3.append({"images": f"mapped to a subtype, {label(g)}", "n": mk(len(r)), **dd.flat("first_choice", ten[g]["top1"]), **dd.flat("first_three", ten[g]["top3"])})
    recalls = []
    for k, c in enumerate(classes):
        r = np.where(y == k)[0]
        s, _ = dd.scored(r, y, P10, y2, pm, cutoff, n_boot, rng, min_n, metrics=("top1", "top3"))
        if s["top1"] is not None:
            recalls.append(s["top1"]["value"])
        t3.append({"images": f"subtype: {c}", "n": mk(len(r)), **dd.flat("first_choice", s["top1"]), **dd.flat("first_three", s["top3"])})
    bacc = float(np.mean(recalls)) if recalls else None
    t3 = pd.DataFrame(t3)

    # ---------------------------------------------------------------- 4. the questions per skin tone group
    C, _, qids = st.contributions(m2, X, "malignant")
    yes = X[list(m2["all_question_ids"])].values.astype(float) >= (0.5 if source == "orig" else 0.0)
    cols = {"question_id": qids, "question": [qs[q] for q in qids]}
    for g in GROUPS:
        for lab, v in (("benign", 0), ("malignant", 1)):
            r = np.intersect1d(rows_of[g], np.where(y2 == v)[0])
            ok = len(r) >= min_n
            cols[f"affirmed, {lab}, {g}"] = np.round(yes[r].mean(0), 4) if ok else [None] * len(qids)
            cols[f"contribution towards malignant, {lab}, {g}"] = np.round(C[r].mean(0), 4) if ok else [None] * len(qids)
    t4 = pd.DataFrame(cols)

    # ---------------------------------------------------------------- checks, and what goes into the repository
    checks = {
        "answering_model": name, "score": score, "run_on_this_machine": str(cfg.answerer.backend) == "qwen_vl",
        "stage_outputs_outside_the_repository": True, "frozen_models": str(a.ridge), "p_malignant_cutoff": cutoff,
        "images": len(ids), "images_per_group": {g: mk(len(rows_of[g])) for g in GROUPS},
        "malignant_per_group": {g: mk(int((y2[rows_of[g]] == 1).sum())) for g in GROUPS},
        "questions": len(need), "questions_worded_as_on_training_images": same_wording, "answers_missing": n_missing,
        "mean_p_yes": float(X[need].values.mean()) if source == "orig" else None,
        "disease_names": int(len(set(disease))), "disease_names_mapped_to_a_subtype": int(len(set(disease[mapped]))),
        "images_mapped_to_a_subtype": int(mapped.sum()), "images_not_mapped": {"benign": mk(int((~mapped & (y2 == 0)).sum())), "malignant": mk(int((~mapped & (y2 == 1)).sum()))},
        "images_whose_mapped_subtype_contradicts_the_label": mk(int(conflict.sum())),
        "subtypes_in_balanced_accuracy": len(recalls), "min_n": min_n, "min_count": min_count, "n_boot": n_boot,
        "bootstrap_over": "images (the set's metadata records no patient)",
    }
    rel_dir = ROOT / d.release_dir / str(cfg.answerer.id)
    rel_dir.mkdir(parents=True, exist_ok=True)
    t1.to_csv(rel_dir / "by_skin_tone.csv", index=False)
    t2.to_csv(rel_dir / "malignant_kinds.csv", index=False)
    t3.to_csv(rel_dir / "ten_subtypes.csv", index=False)
    t4.to_csv(rel_dir / "questions_by_skin_tone.csv", index=False)
    (rel_dir / "checks.json").write_text(json.dumps(checks, indent=2))
    (rel_dir / "summary.md").write_text(summary(name, score, cutoff, GROUPS, two, diff, ref, t2, ten, bacc, checks, label, ctx.run_id))
    shutil.copytree(rel_dir, out / "release", dirs_exist_ok=True)

    p = lambda g, k: "not given" if two[g][k] is None else f"{100 * two[g][k]['value']:.0f}%"
    km = f"Stanford set, {name}: sensitivity {lo_g} {p(lo_g, 'sens')}, {hi_g} {p(hi_g, 'sens')}; specificity {lo_g} {p(lo_g, 'spec')}, {hi_g} {p(hi_g, 'spec')}"
    print("  " + km, flush=True)
    return {"n_images": len(ids), "images_mapped_to_a_subtype": int(mapped.sum()), "released_to": str(Path(d.release_dir) / str(cfg.answerer.id)), "key_metric": km}


def summary(name, score, cutoff, GROUPS, two, diff, ref, t2, ten, bacc, ch, label, run_id) -> str:
    lo_g, hi_g = GROUPS[0], GROUPS[-1]
    au = lambda iv: "not given" if iv is None else f"{iv['value']:.3f} ({iv['lo']:.3f} to {iv['hi']:.3f})"
    pts = lambda iv: "not given" if iv is None else f"{100 * iv['value']:+.0f} points ({100 * iv['lo']:+.0f} to {100 * iv['hi']:+.0f})"
    L = [f"# Stanford Diverse Dermatology Images: the frozen models of {name}, by skin tone group", "",
         f"Run `{run_id}` (stage ddi; data config D6_ddi; answers scored as {score}). Written by the stage from aggregate numbers only: "
         "the images, the metadata and every per-image output stay outside the repository.", "",
         "**The question.** Does the frozen model miss more cancers, or raise more false alarms, on darker skin? "
         f"**Images:** {ch['images']} biopsy-confirmed clinical photographs of the Stanford set, in the groups Fitzpatrick " + ", ".join(f"{g} ({ch['images_per_group'][g]} images, {ch['malignant_per_group'][g]} malignant)" for g in GROUPS) + ".", "",
         "## Checks", "",
         f"- Answered on this machine: {'yes' if ch['run_on_this_machine'] else 'NO'}. Answers missing: {ch['answers_missing']}. "
         f"Questions worded as on the training images: {'yes' if ch['questions_worded_as_on_training_images'] else 'not checked' if ch['questions_worded_as_on_training_images'] is None else 'NO'}.",
         f"- Nothing was fitted here: the models are those of S10 output `{ch['frozen_models']}`, and the cutoff P(malignant) at least {cutoff:.3f} was fixed on the training images to catch 95% of malignant lesions.",
         f"- Intervals are 95% intervals from {ch['n_boot']} resamples of the images; the set records no patient, so they are somewhat too narrow if patients have several images. "
         f"A score is given only where at least {ch['min_n']} images stand behind it; counts under {ch['min_count']} are written as \"<{ch['min_count']}\".",
         f"- Disease names: {ch['disease_names']}, of which {ch['disease_names_mapped_to_a_subtype']} map to one of the ten subtypes ({ch['images_mapped_to_a_subtype']} images). "
         f"Not mapped: {ch['images_not_mapped']['benign']} benign and {ch['images_not_mapped']['malignant']} malignant images. "
         f"Mapped subtype contradicting the set's own label (left unmapped): {ch['images_whose_mapped_subtype_contradicts_the_label']}. The mapping is provisional until the dermatologist has read it.",
         "- Every image is a clinical photograph, and the model was trained mostly on dermoscopy; the last two rows of the first table show the same model on our own validation images for comparison.", "",
         "## Benign against malignant", "",
         "Sensitivity is the share of malignant lesions called malignant at the frozen cutoff, specificity the share of benign lesions cleared; "
         "AUROC is the chance that a malignant lesion gets a higher P(malignant) than a benign one (0.5 is chance).", "",
         "| Images | n (malignant) | Sensitivity | Specificity | AUROC |", "|---|---|---|---|---|"]
    for g in GROUPS + ["all"]:
        s = two[g]
        L.append(f"| Stanford set, {label(g)} | {dd.mask(s['n'], ch['min_count'])} ({dd.mask(s['n_malignant'], ch['min_count'])}) | {dd.pct(s['sens'])} | {dd.pct(s['spec'])} | {au(s['auroc'])} |")
    for k, nm in (("validation_all", "our validation images, every kind"), ("validation_clinical", "our validation images, clinical photographs")):
        s = ref[k]
        L.append(f"| {nm} | {s['n']} ({s['n_malignant']}) | {dd.pct(s['sens'])} | {dd.pct(s['spec'])} | {au(s['auroc'])} |")
    L += ["", f"**Difference, {hi_g} minus {lo_g}:** sensitivity {pts(diff['sens'])}, specificity {pts(diff['spec'])}, AUROC "
          + ("not given" if diff["auroc"] is None else f"{diff['auroc']['value']:+.3f} ({diff['auroc']['lo']:+.3f} to {diff['auroc']['hi']:+.3f})") + ". "
          "An interval that includes 0 means the set cannot tell the two groups apart on that measure.", "",
          "## Sensitivity by kind of malignant lesion", "", "| Malignant lesions | Skin tone group | n | Sensitivity |", "|---|---|---|---|"]
    for r in t2.itertuples(index=False):
        iv = None if pd.isna(r.sensitivity) else {"value": r.sensitivity, "lo": r.sensitivity_lo, "hi": r.sensitivity_hi}
        L.append(f"| {r[0]} | {r[1]} | {r.n} | {dd.pct(iv)} |")
    L += ["", "## Ten subtypes, on the images whose disease maps to one", "",
          "First choice: the true subtype is the one the model names first. First three: it is among the three most probable.", "",
          "| Images | n | First choice | First three |", "|---|---|---|---|"]
    for g in GROUPS + ["all"]:
        L.append(f"| {label(g)} | {dd.mask(ten[g]['n'], ch['min_count'])} | {dd.pct(ten[g]['top1'])} | {dd.pct(ten[g]['top3'])} |")
    L += ["", ("Balanced accuracy (mean first-choice share over the " + f"{ch['subtypes_in_balanced_accuracy']} subtypes with at least {ch['min_n']} images): {100 * bacc:.0f}%."
               if bacc is not None else "No subtype has enough images for a balanced accuracy."), "",
          "## Files", "", "by_skin_tone.csv; malignant_kinds.csv; ten_subtypes.csv (also per subtype); questions_by_skin_tone.csv; checks.json."]
    return "\n".join(L) + "\n"
