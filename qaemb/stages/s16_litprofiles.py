"""S16 Litprofiles: the literature's description of each of the ten subtypes, a short list for dermatologist review,
and how much the subtypes' descriptions overlap.

Input: litprofiles.csv (canonical_profiles.csv from the literature agent, Plan item F). One row per subtype and feature;
the feature is either one of our 500 questions (ID DQxxx) or a feature found in the literature that is not in our
question set (ID B0xxxx, worded as a question by the agent). Every source lesion has a confirmed diagnosis
(histopathology or expert consensus). Columns used:
  supporting_papers       papers that support the feature for this subtype (frequency studies, annotated links, cases)
  strong_papers_towards   papers whose link from the feature to this subtype the agent rated strong (strength 1)
  link_papers_towards     papers with any link towards this subtype
  link_papers_away        papers that link the feature away from this subtype
  pooled_frequency        share of lesions of this subtype showing the feature, pooled over the frequency studies
                          (freq_total_lesions lesions in freq_papers studies)
  example_explanation     one histopathological correlate quoted by the agent, with its source ID

1. Filter: features reported in at least litprofiles.min_papers papers (2, the agent's reported_2plus_papers flag; the
   stage checks that the flag equals supporting_papers >= 2). The input is not pre-filtered: 738 of 1,539 rows pass.
2. Short list for review: at least short_min_supporting supporting papers and at least short_min_strong papers with a
   strong link. A fixed evidence rule rather than a fixed number per subtype (Nicole, 2026-11-25), so subtypes with a
   larger literature keep longer lists and the thinly described ones may keep none.
3. Overlap between subtypes, on both the 2+ lists and the short lists: features shared by each pair, Jaccard index
   (shared over either) and containment (shared over the smaller list, 1 = subset), and per subtype the features listed
   for no other subtype. Two subtypes share a feature when it is listed for both, whatever its frequency in each.

Outputs: profiles_2plus.csv, shortlist.csv, derm_review.xlsx (short list with empty agree / comment columns),
overlap_pairs.csv, literature.html (interactive page; copied to project_narrative/literature.html), summary.md.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from ..config import ROOT, file_hash
from ..models import litprofiles as lp
from .s6_classify import SHORT
from .s9_explore import font_css

UPSTREAM: list[str] = []
VERSION = 1
TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "literature.html"


def key(cfg, ctx) -> dict:
    c = cfg.litprofiles
    return {"litprofiles": c, "csv_sha": file_hash(ROOT / c.csv), "questions_sha": file_hash(ROOT / cfg.questions.csv),
            "template": file_hash(TEMPLATE)}


def topics(cfg) -> dict:
    q = pd.read_csv(ROOT / cfg.questions.csv)
    q = q[q["original"] == 1]
    return dict(zip(q["Question ID"], q["Topic"]))


def names(d: pd.DataFrame) -> dict:
    m = d.drop_duplicates("class_short").set_index("class_short").mapped_class
    return {c: SHORT[m[c]] for c in lp.CLASS_ORDER}


def write_review_xlsx(s: pd.DataFrame, name: dict, rule: str, n2: int, path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    text = [
        "Literature-derived features of the ten subtypes, for review",
        "",
        "Each row is a feature that published studies of lesions with a confirmed diagnosis (histopathology or expert "
        "consensus) report for the subtype named in column A. The features were collected by a literature search and "
        "kept only when reported in at least two papers.",
        f"This sheet lists the {len(s)} of {n2} such features that meet a stricter rule: {rule}. "
        "The full list is on the accompanying web page.",
        "",
        "What we would like from you: for each row, in column 'Agree?', whether the feature is characteristic of the "
        "subtype as you see it in practice (yes / no / unsure), and any comment (for example: true only on dermoscopy, "
        "only in a variant, wording unclear, or a feature you would expect that is missing).",
        "",
        "Columns",
        "Feature: worded as a yes/no question, as it is asked of each image.",
        "In our question set: the question ID if the feature is one of the 500 questions we ask; 'new' if it came from "
        "the literature only.",
        "Supporting papers: papers that report the feature for this subtype.",
        "Strong links: papers that tie the feature to this subtype directly (rated strong by the literature agent).",
        "Papers against: papers that report the feature as pointing away from this subtype.",
        "Frequency: share of lesions of this subtype showing the feature, pooled over the frequency studies, with the "
        "number of lesions and studies behind it (blank where no frequency study reported it).",
        "Histopathological correlate: one example explanation quoted from the literature.",
        "Also listed for: other subtypes for which the feature is also reported in at least two papers.",
    ]
    for i, t in enumerate(text, 1):
        c = ws.cell(i, 1, t)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if i == 1:
            c.font = Font(bold=True, size=13)
        elif t in ("Columns",):
            c.font = Font(bold=True)
    ws.column_dimensions["A"].width = 110

    ws = wb.create_sheet("Review")
    cols = ["Subtype", "#", "Feature", "In our question set", "Supporting papers", "Strong links", "Papers against",
            "Frequency", "Lesions (studies)", "Histopathological correlate", "Also listed for", "Agree? (yes / no / unsure)", "Comment"]
    widths = [24, 5, 52, 12, 11, 9, 9, 10, 12, 60, 34, 14, 40]
    fills = {"benign": "E3EEDF", "indeterminate": "F3EBD3", "malignant": "F6DEDA"}
    for k, (c, w) in enumerate(zip(cols, widths), 1):
        cell = ws.cell(1, k, c)
        cell.font, cell.alignment = Font(bold=True), Alignment(wrap_text=True, vertical="top")
        ws.column_dimensions[get_column_letter(k)].width = w
    dv = DataValidation(type="list", formula1='"yes,no,unsure"', allow_blank=True)
    ws.add_data_validation(dv)
    for r, x in enumerate(s.itertuples(index=False), 2):
        freq = None if pd.isna(x.pooled_frequency) else round(float(x.pooled_frequency), 2)
        les = "" if pd.isna(x.freq_total_lesions) or x.freq_papers == 0 else f"{int(x.freq_total_lesions):,} ({x.freq_papers})"
        vals = [name[x.class_short], x.n_in_class, x.question, x.feature_id if x.ours else "new", x.supporting_papers,
                x.strong_papers_towards, x.link_papers_away, freq, les, x.example_explanation if isinstance(x.example_explanation, str) else "",
                x.also_listed_for, None, None]
        for k, v in enumerate(vals, 1):
            cell = ws.cell(r, k, v)
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if k == 1:
                cell.fill = PatternFill("solid", fgColor=fills[lp.GROUP[x.class_short]])
            if k == 8 and v is not None:
                cell.number_format = "0%"
        dv.add(f"L{r}")
    ws.freeze_panes = "D2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(s) + 1}"
    wb.save(path)


def run(cfg, out: Path, inputs: dict, ctx) -> dict:
    c = cfg.litprofiles
    d = lp.load(ROOT / c.csv)
    name = names(d)
    top = topics(cfg)
    missing = sorted(set(d.loc[d.ours, "feature_id"]) - set(top))
    if missing:
        raise ValueError(f"DQ features not in the question CSV: {missing[:10]}")

    r = lp.two_plus(d, c.min_papers)
    r["subtype"] = r.class_short.map(name)
    r["group"] = r.class_short.map(lp.GROUP)
    r["topic"] = r.feature_id.map(top).fillna("")
    r["short_list"] = lp.short_mask(r, c.short_min_supporting, c.short_min_strong)
    others = r.groupby("feature_id").class_short.apply(set)
    r["also_listed_for"] = [", ".join(name[k] for k in lp.CLASS_ORDER if k in others[f] and k != cl)
                            for f, cl in zip(r.feature_id, r.class_short)]
    r["n_other_classes"] = [len(others[f]) - 1 for f in r.feature_id]
    r["class_rank"] = r.class_short.map({k: i for i, k in enumerate(lp.CLASS_ORDER)})
    # within a subtype: the agent's rank (supporting papers, then strength), ties broken the same way
    r = r.sort_values(["class_rank", "supporting_papers", "strong_papers_towards", "link_papers_towards", "rank"],
                      ascending=[True, False, False, False, True]).reset_index(drop=True)
    r["n_in_class"] = r.groupby("class_short").cumcount() + 1
    keep = ["class_short", "subtype", "group", "n_in_class", "feature_id", "ours", "question", "topic", "short_list",
            "supporting_papers", "strong_papers_towards", "link_papers_towards", "link_papers_away", "strong_papers_away",
            "freq_papers", "pooled_frequency", "freq_total_lesions", "freq_min", "freq_max", "case_reports_present",
            "example_explanation", "also_listed_for", "n_other_classes", "rank", "tier", "shown", "pooled_ids"]
    r[keep].to_csv(out / "profiles_2plus.csv", index=False)

    s = r[r.short_list].copy()
    s["n_in_class"] = s.groupby("class_short").cumcount() + 1
    s[keep].to_csv(out / "shortlist.csv", index=False)
    rule = (f"at least {c.short_min_supporting} supporting papers, of which at least {c.short_min_strong} link the "
            f"feature to the subtype strongly")
    write_review_xlsx(s, name, rule, len(r), out / "derm_review.xlsx")

    o2, os_ = lp.overlap(r, lp.CLASS_ORDER), lp.overlap(s, lp.CLASS_ORDER)
    pairs = pd.concat([lp.overlap_table(o2, "2plus"), lp.overlap_table(os_, "short")])
    pairs.to_csv(out / "overlap_pairs.csv", index=False)

    # ---------------------------------------------------------------- page
    per_class_all = d.groupby("class_short").size().reindex(lp.CLASS_ORDER).fillna(0).astype(int)
    payload = {
        "meta": {"csv": c.csv, "csv_sha": file_hash(ROOT / c.csv), "run_id": ctx.run_id, "n_rows": len(d),
                 "n_features_all": int(d.feature_id.nunique()), "n_2plus": len(r), "n_features_2plus": int(r.feature_id.nunique()),
                 "min_papers": c.min_papers, "short_min_supporting": c.short_min_supporting, "short_min_strong": c.short_min_strong,
                 "n_short": len(s), "questions_csv": cfg.questions.csv},
        "classes": [{"id": k, "name": name[k], "group": lp.GROUP[k], "n_all": int(per_class_all[k]),
                     "mapped": d.loc[d.class_short == k, "mapped_class"].iloc[0]} for k in lp.CLASS_ORDER],
        "rows": [[x.class_short, x.feature_id, x.question, x.topic, x.supporting_papers, x.strong_papers_towards,
                  x.link_papers_towards, x.link_papers_away, x.freq_papers,
                  None if pd.isna(x.pooled_frequency) else round(float(x.pooled_frequency), 3),
                  None if pd.isna(x.freq_total_lesions) else int(x.freq_total_lesions),
                  x.case_reports_present, x.example_explanation if isinstance(x.example_explanation, str) else ""]
                 for x in r.itertuples(index=False)],
        "row_cols": ["cls", "fid", "q", "topic", "sup", "strong", "towards", "away", "fpapers", "freq", "lesions", "cases", "expl"],
    }
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__FONTS__*/", font_css()).replace("__DATA__", data)
    (out / "literature.html").write_text(html, encoding="utf-8")

    # ---------------------------------------------------------------- summary
    f2 = lambda v: "n/a" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{v:.2f}"
    L = ["# S16 litprofiles", "",
         f"Input `{c.csv}` (sha `{payload['meta']['csv_sha']}`): {len(d):,} rows, {d.feature_id.nunique()} distinct features over ten subtypes. "
         f"Reported in at least {c.min_papers} papers: {len(r)} rows ({r.feature_id.nunique()} distinct features; "
         f"{int(r.ours.sum())} rows are our questions, {int((~r.ours).sum())} are features not in our question set). "
         f"Short list ({rule}): {len(s)} rows, {s.feature_id.nunique()} distinct features.", "",
         "| subtype | rows | 2+ papers | short list | of which new | unique to subtype (2+) | unique (short) | most similar (2+, Jaccard) |",
         "|---|---|---|---|---|---|---|---|"]
    for i, k in enumerate(lp.CLASS_ORDER):
        nb = o2["nearest"][k]
        j = o2["jaccard"][i, lp.CLASS_ORDER.index(nb)] if nb else None
        L.append(f"| {name[k]} | {per_class_all[k]} | {o2['size'][k]} | {os_['size'][k]} | {int((~s[s.class_short == k].ours).sum())} | "
                 f"{o2['unique'][k]} | {os_['unique'][k]} | {name[nb] + ' (' + f2(j) + ')' if nb else '-'} |")
    for label, o in (("2+ papers", o2), ("short list", os_)):
        nc = o["n_classes_per_feature"]
        L += ["", f"Features by number of subtypes listing them ({label}): " +
              ", ".join(f"{k} subtype{'s' if k > 1 else ''}: {v}" for k, v in nc.value_counts().sort_index().items()) + "."]
    top5 = pairs[pairs["set"] == "2plus"].sort_values("jaccard", ascending=False).head(8)
    L += ["", "Most similar pairs (2+ papers, by Jaccard):", "", "| pair | shared | Jaccard | containment |", "|---|---|---|---|"]
    for x in top5.itertuples():
        L.append(f"| {name[x.class_a]} / {name[x.class_b]} | {x.shared} | {f2(x.jaccard)} | {f2(x.containment)} |")
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    return {"key_metric": f"{len(r)} features in 2+ papers, {len(s)} on short list", "n_rows": len(d), "n_2plus": len(r),
            "n_short": len(s), "mean_jaccard_2plus": float(np.nanmean(o2["jaccard"][np.triu_indices(10, 1)])),
            "mean_jaccard_short": float(np.nanmean(os_["jaccard"][np.triu_indices(10, 1)]))}
