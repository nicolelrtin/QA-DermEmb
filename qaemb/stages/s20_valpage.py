"""S20 Valpage: the page that reports the validation scores of the 10,000-image ISIC set.

S19 valscore fixes everything on the training images, writes that specification down and scores the validation images
once. This stage only lays its page data (payload.json) into a self-contained page; it computes no score and reads no
label. It adds the provenance (run, stage hashes, experiment labels, links to the two earlier pages) and thumbnails of
the example images, and compares what the page holds with S19's tables.

Order of the page: Overview (abstract and a diagram of what each step is computed from), I Answers, an appendix to I
on the three answering models, II the ten-subtype model, III the benign-against-malignant reference model,
IV Importance, V Clusters, VI Case studies (S21 skintone's payload; further case studies are appended there), Methods. Every score on the page is a validation score; cross-validation scores from the
training images appear in one table under Methods only.

Outputs: page.html (copied to project_narrative/ under a versioned name and as index.html), payload_check.json,
summary.md.
"""
import json
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from ..config import ROOT, file_hash
from .s9_explore import FONTS, NARRATIVE, _clean, _json_default, font_css, thumbnails

UPSTREAM = ["manifest", "embed", "ridge", "qclusters", "dxclusters", "valscore", "skintone"]
VERSION = 5
TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "val_narrative.html"


def key(cfg, ctx) -> dict:
    return {"valpage": cfg.valpage, "template": file_hash(TEMPLATE), "base_css": file_hash(NARRATIVE),
            "fonts": {f: file_hash(TEMPLATE.parent / "fonts" / f) for _, _, f in FONTS}}


def base_css() -> str:
    """The style sheet of the first narrative page, so that all pages keep one look."""
    return re.search(r"<style>(.*?)</style>", NARRATIVE.read_text(encoding="utf-8"), re.S).group(1).replace("/*__FONTS__*/", "")


def plain_keys(o):
    """The rarely affirmed list's internal field names say 'partner'; the page's own source uses 'occurs_with'."""
    if isinstance(o, dict):
        return {k.replace("partner", "occurs_with"): plain_keys(v) for k, v in o.items()}
    if isinstance(o, list):
        return [plain_keys(v) for v in o]
    return o


def run(cfg, out, inputs, ctx) -> dict:
    t = cfg.valpage
    vdir = inputs["valscore"]
    p = plain_keys(json.loads((vdir / "payload.json").read_text()))
    ex = p.pop("examples")
    ids = sorted(ex)
    th = thumbnails([ROOT / ex[i]["path"] for i in ids], int(t.thumb_px), int(t.n_jobs))
    p["thumbs"] = {i: {"b": b, "s": ex[i]["s"]} for i, b in zip(ids, th)}
    p["cs1"] = json.loads((inputs["skintone"] / "payload.json").read_text())       # case study 1, as S21 computed it
    built = datetime.now().strftime("%Y-%m-%d-%H:%M:%S")
    p["meta"] |= {"title": str(t.title), "version": str(t.version), "built": built, "run_id": ctx.run_id, "hashes": dict(ctx.stage_hashes),
                  "experiments": dict(cfg.exp), "pages": {k: str(v) for k, v in t.pages.items()}}
    data = json.dumps(_clean(p), ensure_ascii=False, separators=(",", ":"), allow_nan=False, default=_json_default).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__BASE_CSS__*/", base_css()).replace("/*__FONTS__*/", font_css()).replace("__DATA__", data)
    (out / "page.html").write_text(html, encoding="utf-8")

    # ---------------- the page data against S19's tables
    cl, m = p["cl"], p["meta"]
    main = cl["cuts"][f"{cl['meta']['r_main']:g}"]
    csv = lambda name: pd.read_csv(vdir / name)
    head, clv, rare, per, ans = csv("headline.csv"), csv("clusters_validation.csv"), csv("rare_yes_validation.csv"), csv("tenclass_per_subtype.csv"), csv("answerers_validation.csv")
    conf = pd.read_csv(vdir / "tenclass_confusion.csv", index_col=0)
    sk_comp, sk_val = pd.read_csv(inputs["skintone"] / "composition.csv"), pd.read_csv(inputs["skintone"] / "validation_by_type.csv")
    def _sk(name):
        try:
            return pd.read_csv(inputs["skintone"] / name)
        except pd.errors.EmptyDataError:
            return pd.DataFrame()
    sk_spec, sk_drv = _sk("stress_specificity.csv"), _sk("stress_drivers.csv")
    sk_ans = [a for a in p["cs1"]["stress"]["answerers"] if a.get("answered")]
    sk_dark = next((g for a in sk_ans for g in a["by_group"] if g["group"] == "types IV to VI together"), None)
    sk_dark_csv = sk_spec[(sk_spec.group == "types IV to VI together") & (sk_spec.images_of_kind == "all kinds of image")] if len(sk_spec.columns) else sk_spec
    check = {"validation_images_on_page": m["n_images"], "images_in_confusion_csv": int(conf.values.sum()), "images_in_page_confusion": int(sum(map(sum, p["ten"]["cm"]))),
             "images_per_subtype_on_page": m["sub_n"], "images_per_subtype_in_csv": [int(x) for x in conf.loc[m["subtypes"], m["subtypes"]].sum(1)],
             "clusters_on_page": len(main["clusters"]), "clusters_in_csv": int(len(clv)),
             "pass_on_validation_on_page": int(sum(bool(d["pass_val"]) for d in main["clusters"])),
             "training_shortlist_on_page": int(sum(bool(d["pass_train"]) for d in main["clusters"])), "training_shortlist_passing_on_validation": int(sum(bool(d["pass_train"]) and bool(d["pass_val"]) for d in main["clusters"])), "shortlist_rows_in_csv": int(len(csv("shortlist_validation.csv"))),
             "rare_on_page": len(cl["rare"]), "rare_in_csv": int(len(rare)),
             "subtype_rows_on_page": len(p["ten"]["per"]), "subtype_rows_in_csv": int(len(per)),
             "answering_models_on_page": len(p["cmp"]), "answerer_rows_in_csv": int(len(ans)), "headline_rows_in_csv": int(len(head)),
             "balanced_accuracy_on_page": round(p["ten"]["all"]["bacc"]["value"], 6),
             "case_study_1_validation_images_with_a_type_on_page": p["cs1"]["comp"]["validation"]["n_recorded"],
             "case_study_1_in_composition_csv": int(sk_comp[(sk_comp.split == "validation") & (sk_comp.recorded_fitzpatrick_type != "not recorded")].images.sum()),
             "case_study_1_type_rows_on_page": len(p["cs1"]["val"]["all"]["groups"]) + len(p["cs1"]["val"]["derm"]["groups"]), "case_study_1_type_rows_in_csv": int(len(sk_val)),
             "case_study_1_type_II_first_choice_on_page": p["cs1"]["val"]["all"]["groups"][1]["top1"]["value"],
             "case_study_1_type_II_first_choice_in_csv": round(float(sk_val[(sk_val.images == "all image types") & (sk_val.recorded_fitzpatrick_type == "II")].first_choice_accuracy.iloc[0]), 4),
             "case_study_1_stress_answering_models_on_page": sum(bool(a["answered"]) for a in p["cs1"]["stress"]["answerers"]),
             "case_study_1_stress_answering_models_in_csv": int(sk_spec["answering model"].nunique()) if len(sk_spec.columns) else 0,
             "case_study_1_specificity_types_IV_to_VI_on_page": round(sk_dark["spec"]["all"]["value"], 4) if sk_dark else None,
             "case_study_1_specificity_types_IV_to_VI_in_csv": round(float(sk_dark_csv.specificity.iloc[0]), 4) if len(sk_dark_csv) else None,
             "case_study_1_leading_question_on_page": sk_ans[0]["drivers"]["by_difference"][0]["text"] if sk_ans else None,
             "case_study_1_leading_question_in_csv": str(sk_drv.question.iloc[0]) if len(sk_drv.columns) and len(sk_drv) else None,
             "case_study_1_tone_rows_on_page": len(p["cs1"]["tone"]["validation"]), "case_study_1_tone_rows_in_csv": int(len(pd.read_csv(inputs["skintone"] / "tone_validation.csv"))),
             "thumbnails": len(p["thumbs"]), "word_partner_in_page": int(html.count("partner")),
             "placeholders_left": int(html.count("__DATA__") + html.count("/*__BASE_CSS__*/") + html.count("/*__FONTS__*/")),
             "page_mb": round(len(html.encode("utf-8")) / 1e6, 2)}
    check["consistent"] = bool(check["validation_images_on_page"] == check["images_in_confusion_csv"] == check["images_in_page_confusion"]
                               and check["images_per_subtype_on_page"] == check["images_per_subtype_in_csv"]
                               and check["clusters_on_page"] == check["clusters_in_csv"] and check["rare_on_page"] == check["rare_in_csv"]
                               and check["subtype_rows_on_page"] == check["subtype_rows_in_csv"]
                               and all(check[k + "_on_page"] == check[k + "_in_csv"] for k in ("case_study_1_type_rows", "case_study_1_type_II_first_choice", "case_study_1_stress_answering_models", "case_study_1_specificity_types_IV_to_VI", "case_study_1_leading_question", "case_study_1_tone_rows"))
                               and check["case_study_1_validation_images_with_a_type_on_page"] == check["case_study_1_in_composition_csv"] and check["placeholders_left"] == 0 and check["word_partner_in_page"] == 0)
    (out / "payload_check.json").write_text(json.dumps(check, indent=2))
    ten, two = p["ten"]["all"], p["two"]["all"]
    L = [f"# S20 Valpage: {m['title']} ({m['version']})", "",
         f"Page built {built} from S19's validation scores of {m['n_images']} validation images ({m['n_questions']} questions; models and clusters fixed on "
         f"{m['n_training']} training images): [page.html](page.html) ({check['page_mb']} MB, self-contained). This stage computes no score.", "",
         "Order of the page: Overview; I Answers; appendix to I, the three answering models; II the ten-subtype model; III the benign-against-malignant "
         "reference model; IV Importance; V Clusters; VI Case studies; Methods.", "",
         "## Checks that the page holds what S19 computed", "",
         f"- Validation images: {check['validation_images_on_page']} on the page, {check['images_in_confusion_csv']} in tenclass_confusion.csv; "
         f"images per subtype {'agree' if check['images_per_subtype_on_page'] == check['images_per_subtype_in_csv'] else 'DISAGREE'} with the table's row totals.",
         f"- Clusters at the main cut: {check['clusters_on_page']} on the page, {check['clusters_in_csv']} in clusters_validation.csv; "
         f"{check['training_shortlist_on_page']} on the training shortlist, of which {check['training_shortlist_passing_on_validation']} pass the thresholds on validation; {check['pass_on_validation_on_page']} clusters pass on validation in all.",
         f"- Rarely affirmed findings: {check['rare_on_page']} on the page, {check['rare_in_csv']} in rare_yes_validation.csv.",
         f"- Subtype rows: {check['subtype_rows_on_page']} on the page, {check['subtype_rows_in_csv']} in tenclass_per_subtype.csv. Answering models: {check['answering_models_on_page']}.",
         f"- Case study 1 (S21): {check['case_study_1_validation_images_with_a_type_on_page']} validation images with a recorded type on the page, {check['case_study_1_in_composition_csv']} in composition.csv; "
         f"{check['case_study_1_type_rows_on_page']} rows of scores by type on the page, {check['case_study_1_type_rows_in_csv']} in validation_by_type.csv; first-choice accuracy of type II "
         f"{check['case_study_1_type_II_first_choice_on_page']} and {check['case_study_1_type_II_first_choice_in_csv']}; extra benign images scored for {check['case_study_1_stress_answering_models_on_page']} answering model(s) "
         f"({check['case_study_1_stress_answering_models_in_csv']} in stress_specificity.csv), specificity on types IV to VI {check['case_study_1_specificity_types_IV_to_VI_on_page']} on the page and "
         f"{check['case_study_1_specificity_types_IV_to_VI_in_csv']} in the table, leading question behind the false alarms {check['case_study_1_leading_question_on_page']} and {check['case_study_1_leading_question_in_csv']}; {check['case_study_1_tone_rows_on_page']} rows of tone validation ({check['case_study_1_tone_rows_in_csv']} in tone_validation.csv).",
         f"- Template placeholders left unfilled: {check['placeholders_left']}. Thumbnails embedded: {check['thumbnails']}.",
         f"- All of the above consistent: {'yes' if check['consistent'] else 'NO'}.", "",
         "## Headline numbers shown (from S19)", "",
         f"Ten subtypes on validation: balanced accuracy {ten['bacc']['value']:.3f} ({ten['bacc']['lo']:.3f} to {ten['bacc']['hi']:.3f}), macro-F1 {ten['f1']['value']:.3f}. "
         f"Benign against malignant: AUROC {two['auroc']['value']:.3f} ({two['auroc']['lo']:.3f} to {two['auroc']['hi']:.3f}).", "",
         "## Files", "", "- page.html; payload_check.json."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return {"n_validation_images": m["n_images"], "page_mb": check["page_mb"], "page_consistent": check["consistent"],
            "key_metric": f"validation page: ten subtypes bal. acc. {ten['bacc']['value']:.3f}; {check['training_shortlist_passing_on_validation']} of {check['training_shortlist_on_page']} shortlisted clusters pass on validation "
                          f"({check['pass_on_validation_on_page']} clusters pass in all); page consistent with S19 tables: {check['consistent']}"}
