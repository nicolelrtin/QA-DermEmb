"""S17 Dxclusters: which clusters of questions distinguish the ten subtypes, and a shortened list of them.

S15 groups the questions that the model answers alike and asks why they agree. This stage asks a different thing of
the same clusters: does a cluster tell the diagnoses apart? It reads the answers of the training images only.

Clusters: as S15 (the yes/no judgement P(yes), Spearman's rho across images, complete linkage on 1 - |rho|), cut at
each |rho| in dxclusters.r_grid; the main cut is dxclusters.r_main. Members that move against the cluster's central
question are reversed before anything is computed. A question that joins no cluster is kept as a single question and
gets the same statistics where they are defined. At r_main the clusters must equal S15's (checked).

Per cluster (and per single question):
  score            mean of the members' standardised P(yes), opposite members reversed (as S15)
  AUROC            one-versus-rest AUROC of the score for each of the ten subtypes. Above 0.5 = higher in that subtype
                   (in the direction of the central question), below 0.5 = lower. Ranked by distance from 0.5: the
                   best subtype, its AUROC, the second best, and the gap between the two distances (how far the
                   cluster belongs to one subtype rather than two)
  ridge            from S10's ten-subtype ridge on the Directional Score, fitted on all training images (the frozen
                   final model; standardised coefficients): the members' coefficients summed per subtype with opposite
                   members reversed, and the total of the absolute sums over the ten subtypes. S10 keeps no
                   coefficients of its cross-validation fits, so these are the all-train coefficients
  yes rate         share of images on which each member is answered "yes" (P(yes) >= 0.5); the highest and the second
                   highest among the members
  yes/no overlap   of the images where one member is affirmed, the share where another is too (for opposite pairs, the
                   share where it is not); mean over ordered pairs whose first member is affirmed on at least
                   yes_floor of the images; with the value expected for unrelated questions, and phi
  affirmed         an image affirms the cluster when more than half of its members are answered in its direction; the
                   share of each subtype's images that do
  set aside        clusters in which no member is affirmed on at least yes_floor of the images: their agreement can
                   only lie in how firmly the model says "no"
Rarely affirmed ("rare yes"): questions, and clusters, affirmed on at least rare.min_images images but fewer than
rare.max_share of them. For each: the often-affirmed cluster (or single question) that holds the largest share of its
"yes" images beyond that partner's own rate (a question's own cluster counts, with the question left out), and the
subtype make-up of its "yes" images against the base rates (top subtype = the one most over-represented).
Shortened list: clusters whose best subtype's AUROC is at least `auroc_dist` from 0.5, with at least two members each
affirmed on at least `yes` of the images, overlap at least `overlap`, and summed ridge weight at least `ridge`.
Counted over the grid in dxclusters.grid and written out at dxclusters.default. Staying correlated after the subtype
is removed (S15's within-subtype and strict controls) is deliberately not a criterion: we want the clusters that
distinguish diagnoses, not those that persist inside one.

Checks (reported apart from the results): clusters equal S15's; no pair inside a cluster disagrees in sign; AUROCs
with shuffled subtype labels; the AUROC routine against scikit-learn; ridge coefficients complete and summing to zero
over the subtypes; only training images read; how often two halves of the images name the same best subtype.
S15's own checks (shuffled answers, split halves, share of same-prompt pairs) are quoted from its output.

Caveat: the AUROC and ridge lines select on the outcome with the same training images, and the questions themselves
were chosen by the lasso for the ten subtypes on the beta images. The list is to be confirmed on the validation images.

Outputs: clusters.csv, cluster_members.csv, single_questions.csv, clusters_all_cuts.csv, overlap_pairs.csv,
survivors_grid.csv, shortlist.csv, rare_yes.csv, checks.json, payload.json (for the page), summary.md.
"""
import json

import numpy as np
import pandas as pd

from ..config import ROOT, file_hash
from ..models import dxclusters as dx
from ..models import qclusters as qc
from .s6_classify import GROUPS, load_labels

UPSTREAM = ["manifest", "embed", "ridge", "qclusters"]
VERSION = 1


def key(cfg, ctx) -> dict:
    return {"dxclusters": cfg.dxclusters, "absolute": cfg.qclusters.absolute, "main_component": cfg.qclusters.main_component,
            "kinds": cfg.explore.kinds, "seed": cfg.seed, "label_columns": cfg.classify.label_columns,
            "labels_sha": file_hash(ROOT / cfg.data.root / cfg.data.manifest)}


def run(cfg, out, inputs, ctx) -> dict:
    with pd.option_context("future.infer_string", False):
        return _run(cfg, out, inputs, ctx)


def _r(v, d=3):
    return None if v is None or not np.isfinite(v) else round(float(v), d)


def _run(cfg, out, inputs, ctx) -> dict:
    c = cfg.dxclusters
    rng = np.random.default_rng(cfg.seed)
    man = pd.read_parquet(inputs["manifest"] / "manifest.parquet")
    if "split" in man and cfg.split.strategy == "manifest":
        other = sorted(set(man.split) - {"train"})
        if other:
            raise SystemExit(f"dxclusters reads training images only; the manifest also holds {other}")
    lab = load_labels(cfg, man)
    ids = list(lab.image_id)
    qt = pd.read_parquet(inputs["embed"] / "questions.parquet")
    qt = qt[qt.kind.isin(list(cfg.explore.kinds))].reset_index(drop=True)
    a = pd.read_parquet(inputs["embed"] / "answers.parquet", columns=["image_id", "question_id", "original", "p_yes"])
    a = a[a.original.astype(int) == 1]
    P = a.pivot(index="image_id", columns="question_id", values="p_yes").loc[ids]
    s15 = json.loads((inputs["qclusters"] / "payload.json").read_text())
    qids = list(s15["meta"]["qids"])                       # S15's questions (those with variation), in its order
    qt = qt.set_index("question_id").loc[qids].reset_index()
    F = P[qids].values.astype(float)
    N, Q = F.shape
    topics = qt.topic.astype(object).values
    sub_order = sorted(lab.c10.unique(), key=lambda s: (GROUPS.index(lab.c3[lab.c10 == s].iloc[0]), s))
    grp3 = [lab.c3[lab.c10 == s].iloc[0] for s in sub_order]
    K = len(sub_order)
    y = np.array([sub_order.index(v) for v in lab.c10.values])
    sub_n = np.bincount(y, minlength=K)
    print(f"  {N} training images x {Q} questions, {K} subtypes ({sub_n.min()} to {sub_n.max()} images each)", flush=True)

    R = qc.corr(qc.zscore(qc.ranks(F)))
    L = qc.complete_tree(R, bool(cfg.qclusters.absolute))
    Z = qc.zscore(F)
    B = F >= 0.5
    nyes = B.sum(0)
    floor = max(1, int(round(float(c.yes_floor) * N)))

    # ridge: ten-subtype final model of S10 (all questions, all training images), standardised coefficients
    wt = pd.read_csv(inputs["ridge"] / "final_models" / "flat_10c_all_weights.csv").set_index("question_id")
    missing = [q for q in qids if q not in wt.index]
    if missing:
        raise SystemExit(f"S10's ten-subtype weights lack {len(missing)} of the clustered questions: {missing[:5]}")
    W = wt.loc[qids, [f"weight_{s}" for s in sub_order]].values.astype(float)
    fm = pd.read_csv(inputs["ridge"] / "final_models" / "final_models.csv")
    fm = fm[(fm.task == "flat_10c") & (fm.set == "all")].iloc[0]
    q_ridge_total = np.abs(W).sum(1)

    # every question on its own: AUROC per subtype, for the member tables and the rare-yes list
    Aq = dx.auroc_matrix(Z, y, K)
    pq = dx.peak(Aq)

    def describe(r_min: float) -> tuple[list[dict], np.ndarray]:
        groups = dx.groups_at(L, R, r_min)
        S = dx.group_scores(Z, groups)
        A = dx.auroc_matrix(S, y, K)
        pk = dx.peak(A)
        RS = dx.ridge_sums(W, groups)
        rows, no = [], 0
        for i, g in enumerate(groups):
            mem, sg = g["members"], g["signs"]
            multi = len(mem) >= 2
            no += multi
            yr = nyes[mem] / N
            ys = np.sort(yr)[::-1]
            on = dx.affirmed(B, mem, sg)
            yo = dx.yes_overlap(B, mem, sg, floor) if multi else {"overlap": np.nan, "expected": np.nan, "phi": np.nan, "n_pairs_overlap": 0, "n_pairs_phi": 0, "pairs": []}
            pv = qc.pair_values(R, mem, sg) if multi else np.array([np.nan])
            pi, pj = np.triu_indices(len(mem), 1)
            tc = pd.Series(topics[mem]).value_counts()
            top = np.argsort(-S[:, i], kind="stable")[: int(c.n_examples)]
            rows.append({
                "r_min": r_min, "no": int(no) if multi else None, "n": int(len(mem)), "members": [int(v) for v in mem],
                "signs": [int(v) for v in sg], "central": int(g["central"]), "n_reversed": int((sg < 0).sum()),
                "mean_abs_rho": float(np.mean(pv)), "min_abs_rho": float(np.min(pv)), "sign_conflicts": int((pv < 0).sum()) if multi else 0,
                "n_topics": int(len(tc)), "same_prompt_pair_share": float((topics[mem][pi] == topics[mem][pj]).mean()) if multi else np.nan,
                "yes": [float(v) for v in yr], "yes_top": float(ys[0]), "yes_second": float(ys[1]) if multi else float(ys[0]),
                "set_aside": bool(ys[0] < float(c.yes_floor)),
                "overlap": yo["overlap"], "expected": yo["expected"], "phi": yo["phi"], "n_pairs_overlap": yo["n_pairs_overlap"],
                "n_pairs_phi": yo["n_pairs_phi"], "pairs": yo["pairs"],
                "affirmed": float(on.mean()), "aff_sub": [float(on[y == k].mean()) for k in range(K)],
                "auroc": [float(v) for v in A[i]], "best": int(pk.best[i]), "best_auroc": float(pk.best_auroc[i]),
                "best_dist": float(pk.best_dist[i]), "second": int(pk.second[i]), "second_auroc": float(pk.second_auroc[i]), "gap": float(pk.gap[i]),
                "ridge": [float(v) for v in RS[i]], "ridge_total": float(np.abs(RS[i]).sum()),
                "ridge_best": float(RS[i][pk.best[i]]), "examples": [ids[j] for j in top]})
        return rows, S

    cuts, scores = {}, {}
    for r_min in c.r_grid:
        cuts[float(r_min)], scores[float(r_min)] = describe(float(r_min))
    r0 = float(c.r_main)
    main, S0 = cuts[r0], scores[r0]
    cl = [d for d in main if d["n"] >= 2]
    singles = [d for d in main if d["n"] == 1]

    # stability of the best subtype across disjoint halves (main cut)
    hs = dx.half_split_peak(S0, y, K, rng, int(c.n_split))
    for i, d in enumerate(main):
        d["half_same_peak"] = float(hs["same_peak_share"][i])
        d["half_auroc_diff"] = float(hs["peak_auroc_abs_diff"][i])

    # ---------------- checks
    from sklearn.metrics import roc_auc_score
    lab15 = np.array(s15["comp"][cfg.qclusters.main_component]["labels"])
    same15 = None
    if abs(float(s15["meta"]["r_min"]) - r0) < 1e-9:
        mine = np.empty(Q, int)
        for d in main:
            mine[d["members"]] = d["members"][0]
        theirs = np.array([np.where(lab15 == lab15[i])[0].min() for i in range(Q)])
        first = np.array([min(np.where(mine == mine[i])[0]) for i in range(Q)])
        signs15 = {tuple(d["members"]): d["signs"] for d in s15["comp"][cfg.qclusters.main_component]["clusters"]}
        same15 = bool((theirs == first).all() and all(signs15.get(tuple(d["members"])) == d["signs"] for d in cl))
    sk = max(abs(roc_auc_score(y == k, S0[:, i]) - main[i]["auroc"][k]) for i in range(0, len(main), 7) for k in range(K))
    shuf = dx.shuffled_label_auroc(S0, y, K, rng, int(c.n_perm))
    st15 = next(s for s in s15["stability"] if s["component"] == cfg.qclusters.main_component)
    pr15 = next(p for p in s15["pairs"] if p["component"] == cfg.qclusters.main_component and p["control"] == "none" and abs(p["r_min"] - r0) < 1e-9)
    agree = [np.sign(d["ridge_best"]) == np.sign(d["best_auroc"] - 0.5) for d in cl]
    checks = {
        "clusters_equal_s15": same15, "sign_conflicts": {str(r): int(sum(d["sign_conflicts"] for d in v)) for r, v in cuts.items()},
        "auroc_vs_sklearn_max_abs_diff": float(sk), "shuffled_labels": shuf,
        "ridge_coefficients": {"questions_covered": int(Q), "max_abs_sum_over_subtypes": float(np.abs(W.sum(1)).max()),
                               "lambda": float(fm["lambda"]), "n_images": int(fm.n_images), "source": str(cfg.ridge.source)},
        "splits_read": sorted(set(man.split)) if "split" in man else None,
        "s15": {"null_max_abs_rho": s15["null_max_r"][cfg.qclusters.main_component], "split_half_ari_mean": st15["split_half_ari_mean"],
                "split_half_ari_min": st15["split_half_ari_min"], "split_half_ari_max": st15["split_half_ari_max"],
                "same_prompt_share_of_strong_pairs": pr15["same_prompt_share_of_those"], "same_prompt_base_rate": pr15["same_prompt_base_rate"]},
        "half_same_peak_median_clusters": float(np.median([d["half_same_peak"] for d in cl])),
        "ridge_and_auroc_same_direction": {"n": int(sum(agree)), "of": len(agree)},
    }
    (out / "checks.json").write_text(json.dumps(checks, indent=2))

    # ---------------- tables
    qtext = qt.question.values

    def member_text(d):
        return " | ".join(("(reversed) " if s < 0 else "") + qtext[i] for i, s in zip(d["members"], d["signs"]))

    def flat(d):
        row = {"r_min": d["r_min"], "cluster": d["no"], "n_questions": d["n"], "central_question": qtext[d["central"]],
               "questions": member_text(d), "question_ids": " ".join(qids[i] for i in d["members"]),
               "n_reversed": d["n_reversed"], "n_topics": d["n_topics"], "same_prompt_pair_share": d["same_prompt_pair_share"],
               "mean_abs_rho": d["mean_abs_rho"], "min_abs_rho": d["min_abs_rho"],
               "yes_rate_highest": d["yes_top"], "yes_rate_second": d["yes_second"],
               "yes_rates": " ".join(f"{v:.3f}" for v in d["yes"]), "set_aside_never_affirmed": d["set_aside"],
               "yes_no_overlap": d["overlap"], "overlap_expected_if_unrelated": d["expected"], "phi": d["phi"],
               "share_of_images_affirmed": d["affirmed"],
               "best_subtype": sub_order[d["best"]], "best_auroc": d["best_auroc"],
               "direction_in_best_subtype": "higher" if d["best_auroc"] > 0.5 else "lower", "best_distance_from_half": d["best_dist"],
               "highest_subtype": sub_order[int(np.argmax(d["auroc"]))], "highest_auroc": float(np.max(d["auroc"])),
               "lowest_subtype": sub_order[int(np.argmin(d["auroc"]))], "lowest_auroc": float(np.min(d["auroc"])),
               "second_subtype": sub_order[d["second"]], "second_auroc": d["second_auroc"], "gap_to_second": d["gap"],
               "ridge_total": d["ridge_total"], "ridge_in_best_subtype": d["ridge_best"]}
        if "half_same_peak" in d:
            row["same_best_subtype_in_two_halves"] = d["half_same_peak"]
        row |= {f"auroc_{s}": d["auroc"][k] for k, s in enumerate(sub_order)}
        row |= {f"ridge_{s}": d["ridge"][k] for k, s in enumerate(sub_order)}
        row |= {f"affirmed_{s}": d["aff_sub"][k] for k, s in enumerate(sub_order)}
        return row

    dflt = c.default
    tab = pd.DataFrame([flat(d) for d in cl])
    stat = pd.DataFrame({"best_dist": [d["best_dist"] for d in cl], "yes_second": [d["yes_second"] for d in cl],
                         "overlap": [d["overlap"] for d in cl], "ridge_total": [d["ridge_total"] for d in cl]})
    ok0 = dx.passes(stat, float(dflt.auroc_dist), float(dflt.yes), float(dflt.overlap), float(dflt.ridge))
    tab["on_shortened_list"] = ok0
    for d, v in zip(cl, ok0):
        d["pass_default"] = bool(v)
    tab.to_csv(out / "clusters.csv", index=False)
    short = tab[tab.on_shortened_list].sort_values(["best_subtype", "best_distance_from_half"], ascending=[True, False])
    short.to_csv(out / "shortlist.csv", index=False)
    pd.DataFrame([flat(d) | {"question_id": qids[d["central"]], "topic": topics[d["central"]]} for d in singles]).drop(
        columns=["cluster", "questions", "question_ids", "n_reversed", "n_topics", "same_prompt_pair_share", "mean_abs_rho", "min_abs_rho",
                 "yes_rate_second", "yes_rates", "yes_no_overlap", "overlap_expected_if_unrelated", "phi"]).rename(
        columns={"central_question": "question", "yes_rate_highest": "yes_rate"}).to_csv(out / "single_questions.csv", index=False)
    pd.DataFrame([flat(d) for r in cuts for d in cuts[r] if d["n"] >= 2]).to_csv(out / "clusters_all_cuts.csv", index=False)
    pd.DataFrame([{"cluster": d["no"], "question_id": qids[i], "question": qtext[i], "topic": topics[i],
                   "direction": "reversed" if s < 0 else "with the central question", "central": bool(i == d["central"]),
                   "n_yes": int(nyes[i]), "yes_rate": nyes[i] / N,
                   "own_best_subtype": sub_order[pq.best[i]], "own_best_auroc": pq.best_auroc[i], "own_ridge_total": q_ridge_total[i]}
                  for d in cl for i, s in zip(d["members"], d["signs"])]).to_csv(out / "cluster_members.csv", index=False)
    pd.DataFrame([{"cluster": d["no"], "given_question": qtext[p["given"]], "other_question": qtext[p["other"]],
                   "opposite_pair": p["opposite"], "images_where_given_is_yes": p["n_given"],
                   "share_where_other_agrees": p["share"], "expected_if_unrelated": p["expected"]}
                  for d in cl for p in d["pairs"]]).to_csv(out / "overlap_pairs.csv", index=False)

    # ---------------- survivors over the grid of lines
    g = c.grid
    grid = []
    for r_min in g.r_min:
        cc = [d for d in cuts[float(r_min)] if d["n"] >= 2]
        st = pd.DataFrame({"best_dist": [d["best_dist"] for d in cc], "yes_second": [d["yes_second"] for d in cc],
                           "overlap": [d["overlap"] for d in cc], "ridge_total": [d["ridge_total"] for d in cc]})
        for ad in g.auroc_dist:
            for ye in g.yes:
                for ov in g.overlap:
                    for rd in g.ridge:
                        ok = dx.passes(st, float(ad), float(ye), float(ov), float(rd))
                        grid.append({"r_min": float(r_min), "auroc_distance_from_half": float(ad), "yes_rate_two_members": float(ye),
                                     "yes_no_overlap": float(ov), "ridge_total": float(rd), "clusters": len(cc), "surviving": int(ok.sum()),
                                     "questions_in_them": int(sum(d["n"] for d, v in zip(cc, ok) if v)),
                                     "subtypes_covered": int(len({d["best"] for d, v in zip(cc, ok) if v}))})
    grid = pd.DataFrame(grid)
    grid.to_csv(out / "survivors_grid.csv", index=False)

    # ---------------- rarely affirmed questions and clusters
    rr = c.rare
    lo_n, hi_share = int(rr.min_images), float(rr.max_share)
    rare_rows = []
    cand = [("question", i, B[:, i], None) for i in range(Q) if lo_n <= nyes[i] < hi_share * N]
    onc = {d["no"]: dx.affirmed(B, d["members"], d["signs"]) for d in cl}
    cand += [("cluster", d["no"], onc[d["no"]], d) for d in cl if lo_n <= onc[d["no"]].sum() < hi_share * N]
    for kind, ref, on, d in cand:
        # partners: every other cluster or single question at the main cut that is affirmed often; a question's own
        # cluster counts with the question itself left out
        part, names, pinfo = [], [], []
        for h in main:
            keep = [(m, s) for m, s in zip(h["members"], h["signs"]) if not (kind == "question" and m == ref)]
            if not keep or (kind == "cluster" and h is d):
                continue
            pon = dx.affirmed(B, [m for m, _ in keep], np.array([s for _, s in keep]))
            if pon.mean() >= hi_share:
                part.append(pon)
                names.append(h)
                pinfo.append(len(keep) < h["n"])
        comp = dx.composition(on, y, K)
        ks = int(np.argmax(comp["share"] - sub_n / N))          # the subtype most over-represented among its "yes" images
        row = {"kind": kind, "question_or_cluster": qtext[ref] if kind == "question" else f"cluster {ref}: " + member_text(d),
               "question_id": qids[ref] if kind == "question" else "", "cluster": ref if kind == "cluster" else next((h["no"] for h in cl if ref in h["members"]), None),
               "n_yes": int(on.sum()), "yes_rate": float(on.mean())}
        if part:
            j, inside, base = dx.best_partner(on, np.column_stack(part), np.zeros(len(part), bool))
            h = names[j]
            row |= {"partner": (f"cluster {h['no']}: " if h["n"] >= 2 else "question: ") + member_text(h) + (" (without this question)" if pinfo[j] else ""),
                    "partner_cluster": h["no"], "partner_central": int(h["central"]), "partner_is_own_cluster": bool(pinfo[j]),
                    "share_of_its_yes_inside_partner": inside, "partner_share_of_all_images": base, "excess_inside_partner": inside - base}
        else:
            row |= {"partner": "", "partner_cluster": None, "partner_central": None, "partner_is_own_cluster": False,
                    "share_of_its_yes_inside_partner": np.nan, "partner_share_of_all_images": np.nan, "excess_inside_partner": np.nan}
        row |= {"top_subtype": sub_order[ks], "top_subtype_images": int(comp["count"][ks]), "top_subtype_share_of_its_yes": float(comp["share"][ks]),
                "top_subtype_base_share": float(sub_n[ks] / N), "top_subtype_ratio_to_base": float(comp["ratio"][ks]),
                "share_of_top_subtype_affirmed": float(comp["within_subtype"][ks])}
        row["strong_partner"] = bool(np.nan_to_num(row["share_of_its_yes_inside_partner"]) >= float(rr.partner_inside)
                                     and np.nan_to_num(row["excess_inside_partner"]) >= float(rr.partner_excess))
        row["strong_subtype"] = bool(row["top_subtype_ratio_to_base"] >= float(rr.subtype_ratio) and row["top_subtype_share_of_its_yes"] >= float(rr.subtype_share))
        row |= {f"yes_images_{s}": int(comp["count"][k]) for k, s in enumerate(sub_order)}
        row["x_ref"], row["x_ks"], row["x_comp"] = int(ref), ks, [float(v) for v in comp["share"]]
        row["x_auroc"] = [float(v) for v in (Aq[ref] if kind == "question" else d["auroc"])]
        rare_rows.append(row)
    rare = pd.DataFrame(rare_rows)
    rare["strong"] = rare.strong_partner | rare.strong_subtype
    rare["n_strong"] = rare.strong_partner.astype(int) + rare.strong_subtype.astype(int)
    rare = rare.sort_values(["n_strong", "top_subtype_share_of_its_yes"], ascending=[False, False]).drop(columns="n_strong").reset_index(drop=True)
    rare.drop(columns=[x for x in rare.columns if x.startswith("x_")]).to_csv(out / "rare_yes.csv", index=False)

    # ---------------- payload for the page
    def slim(d):
        o = {k: d[k] for k in ("no", "n", "members", "signs", "central", "n_topics", "set_aside", "best", "second", "examples") if k in d}
        o |= {k: _r(d[k]) for k in ("mean_abs_rho", "min_abs_rho", "same_prompt_pair_share", "yes_top", "yes_second", "overlap", "expected", "phi",
                                     "affirmed", "best_auroc", "best_dist", "second_auroc", "gap", "ridge_total", "ridge_best", "half_same_peak") if k in d}
        o |= {"yes": [_r(v, 4) for v in d["yes"]], "auroc": [_r(v) for v in d["auroc"]], "ridge": [_r(v) for v in d["ridge"]],
              "aff_sub": [_r(v, 4) for v in d["aff_sub"]]}
        return o

    payload = {
        "meta": {"n_images": N, "n_questions": Q, "r_grid": [float(v) for v in c.r_grid], "r_main": r0, "yes_floor": float(c.yes_floor),
                 "yes_floor_images": floor, "rare": {"min_images": lo_n, "max_share": hi_share, "max_images": int(np.ceil(hi_share * N)) - 1,
                                                     "partner_inside": float(rr.partner_inside), "partner_excess": float(rr.partner_excess),
                                                     "subtype_ratio": float(rr.subtype_ratio), "subtype_share": float(rr.subtype_share)},
                 "subtypes": sub_order, "groups3": grp3, "sub_n": [int(v) for v in sub_n],
                 "default": {k: float(v) for k, v in dflt.items()}, "grid": {k: [float(x) for x in v] for k, v in g.items()},
                 "ridge": checks["ridge_coefficients"], "single_question_ridge_median": float(np.median(q_ridge_total))},
        "questions": {"id": qids, "text": list(qtext), "topic": list(topics), "n_yes": [int(v) for v in nyes],
                      "auroc": np.round(Aq, 3).tolist(), "ridge": np.round(W, 3).tolist(),
                      "best": [int(v) for v in pq.best], "best_auroc": [_r(v) for v in pq.best_auroc]},
        "cuts": {f"{r:g}": {"clusters": [slim(d) for d in v if d["n"] >= 2], "singles": [slim(d) for d in v if d["n"] == 1]} for r, v in cuts.items()},
        "rare": [{"kind": r.kind, "ref": r.x_ref, "n_yes": r.n_yes, "partner_cluster": None if pd.isna(r.partner_cluster) else int(r.partner_cluster),
                  "partner_central": None if pd.isna(r.partner_central) else int(r.partner_central), "partner_own": bool(r.partner_is_own_cluster),
                  "inside": _r(r.share_of_its_yes_inside_partner), "base": _r(r.partner_share_of_all_images), "top": int(r.x_ks),
                  "top_n": r.top_subtype_images, "top_share": _r(r.top_subtype_share_of_its_yes), "ratio": _r(r.top_subtype_ratio_to_base, 2),
                  "within": _r(r.share_of_top_subtype_affirmed), "comp": [_r(v) for v in r.x_comp], "auroc": [_r(v) for v in r.x_auroc],
                  "strong_partner": bool(r.strong_partner), "strong_subtype": bool(r.strong_subtype)} for r in rare.itertuples()],
        "grid": grid.to_dict("records"), "checks": checks}
    (out / "payload.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), default=float))

    n_short = int(ok0.sum())
    write_summary(out, cfg, payload, tab, short, rare, grid, checks, cl, singles, sub_order, qtext)
    return {"n_images": N, "n_questions": Q, "clusters": len(cl), "questions_in_clusters": int(sum(d["n"] for d in cl)),
            "single_questions": len(singles), "set_aside": int(sum(d["set_aside"] for d in cl)), "shortened_list": n_short,
            "surviving_min": int(grid.surviving.min()), "surviving_max": int(grid.surviving.max()),
            "rare_yes": int(len(rare)), "rare_yes_strong": int(rare.strong.sum()),
            "key_metric": f"absolute rho >= {r0:g}: {len(cl)} clusters, {n_short} on the shortened list ({int(grid.surviving.min())} to {int(grid.surviving.max())} over the grid); "
                          f"{int(rare.strong.sum())} of {len(rare)} rare-yes strongly associated"}


def write_summary(out, cfg, payload, tab, short, rare, grid, checks, cl, singles, sub_order, qtext):
    m, c = payload["meta"], cfg.dxclusters
    N, r0, d0 = m["n_images"], m["r_main"], m["default"]
    f = lambda v, d=2: "n/a" if v is None or (isinstance(v, float) and not np.isfinite(v)) else f"{v:.{d}f}"
    pc = lambda v, d=0: "n/a" if v is None or not np.isfinite(v) else f"{100 * v:.{d}f}%"
    s15, sh = checks["s15"], checks["shuffled_labels"]
    L = [f"# S17 Dxclusters: clusters of questions that distinguish the ten subtypes", "",
         f"{m['n_questions']} questions on {N} training images. Clusters as in S15 (Spearman's rho on the yes/no judgement, complete linkage on "
         f"1 - |rho|), main cut |rho| = {r0:g}: {len(cl)} clusters holding {sum(d['n'] for d in cl)} questions, and {len(singles)} questions that "
         f"join no cluster. Members that move against a cluster's central question are reversed before anything is computed.", "",
         "The numbers below come from the training images only. The AUROC and ridge lines select on the diagnosis with these same images, "
         "and the questions were already chosen by the lasso for the ten subtypes on the beta images, so the shortened list is a proposal "
         "to be confirmed on the validation images.", "",
         "## Checks that the analysis did what it should", "",
         f"- The clusters at |rho| = {r0:g} are the same as S15's, member for member and direction for direction: "
         f"{'yes' if checks['clusters_equal_s15'] else 'NO' if checks['clusters_equal_s15'] is False else 'not compared (different cut)'}.",
         f"- Pairs inside a cluster whose direction contradicts the cluster's, after reversing the opposite members: "
         + ", ".join(f"{v} at |rho| = {float(k):g}" for k, v in checks["sign_conflicts"].items()) + ". Any value above 0 would mean the "
         "reversals are inconsistent.",
         f"- Chance level of the correlations (from S15): after shuffling each question's answers across images the largest |rho| between "
         f"any two questions is {f(s15['null_max_abs_rho'])}, far below the cut.",
         f"- Stability of the clustering (from S15): two disjoint halves of the images give clusterings that agree with an adjusted Rand "
         f"index of {f(s15['split_half_ari_mean'])} on average ({f(s15['split_half_ari_min'])} to {f(s15['split_half_ari_max'])}; 1 = identical, 0 = chance).",
         f"- Same prompt (from S15): {pc(s15['same_prompt_share_of_strong_pairs'])} of the question pairs at rho >= {r0:g} were asked in the same "
         f"prompt, against {pc(s15['same_prompt_base_rate'])} of all pairs. The per-cluster share is in clusters.csv.",
         f"- AUROC with the subtype labels shuffled across images ({sh['n_perm']} shuffles): mean {f(sh['mean_auroc'], 3)}, mean distance from 0.5 "
         f"{f(sh['mean_dist'], 3)}, largest distance in any cluster and subtype {f(sh['max_dist'], 3)}; a cluster's best subtype reaches "
         f"{f(sh['best_dist_95'], 3)} from 0.5 in 5% of shuffles. Real distances have to be read against these.",
         f"- The AUROC routine agrees with scikit-learn to within {checks['auroc_vs_sklearn_max_abs_diff']:.1e}.",
         f"- Ridge coefficients: S10's ten-subtype model on the {('Directional Score' if checks['ridge_coefficients']['source'] == 'dir' else 'P(yes)')}, "
         f"fitted on all {checks['ridge_coefficients']['n_images']} training images (lambda {checks['ridge_coefficients']['lambda']:.0f}); all "
         f"{checks['ridge_coefficients']['questions_covered']} questions have coefficients, and each question's ten coefficients sum to "
         f"{checks['ridge_coefficients']['max_abs_sum_over_subtypes']:.1e} at most (they should sum to zero). These are all-train coefficients: "
         "S10 does not keep the coefficients of its cross-validation fits.",
         f"- Images read: split {checks['splits_read']} only. No validation or test image enters this stage.",
         f"- Best subtype in two halves: across {int(c.n_split)} splits of the images into disjoint halves, the median cluster names the same "
         f"best subtype in both halves in {pc(checks['half_same_peak_median_clusters'])} of splits (per cluster in clusters.csv).", "",
         "## Results", "",
         f"### The clusters at |rho| = {r0:g}", "",
         f"Of the {len(cl)} clusters, {sum(d['set_aside'] for d in cl)} are set aside because no member is answered \"yes\" on at least "
         f"{pc(m['yes_floor'])} of the images ({m['yes_floor_images']} images): their agreement can only lie in how firmly the model says \"no\". "
         f"In {sum(d['yes_second'] >= m['yes_floor'] for d in cl)} clusters at least two members reach that line.", "",
         "How to read the columns: AUROC is the cluster's score for one subtype against the other nine; 0.5 means no separation, above 0.5 the "
         "cluster is higher in that subtype (in the direction of its central question), below 0.5 lower. Gap is how much further from 0.5 the "
         "best subtype is than the second best. Overlap is the share of images where a second member agrees, given that one member is "
         "answered \"yes\"; the value in brackets is what unrelated questions would give. Ridge is the total of the summed coefficients over the "
         f"ten subtypes; a single question has a median of {f(m['single_question_ridge_median'])}.", "",
         "| cluster | questions | central question | best subtype | AUROC | gap | yes rate (highest, second) | overlap (expected) | phi | ridge | on the list |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in sorted(cl, key=lambda d: -d["best_dist"]):
        L.append(f"| {d['no']} | {d['n']}{' (' + str(d['n_reversed']) + ' reversed)' if d['n_reversed'] else ''} | {qtext[d['central']]} | "
                 f"{sub_order[d['best']]} ({'higher' if d['best_auroc'] > .5 else 'lower'}) | {f(d['best_auroc'], 3)} | {f(d['gap'], 3)} | "
                 f"{pc(d['yes_top'], 1)}, {pc(d['yes_second'], 1)} | {f(d['overlap'])} ({f(d['expected'])}) | {f(d['phi'])} | {f(d['ridge_total'])} | "
                 f"{'yes' if d.get('pass_default') else 'set aside' if d['set_aside'] else 'no'} |")
    agree = checks["ridge_and_auroc_same_direction"]
    L += ["", f"In {agree['n']} of {agree['of']} clusters the summed ridge coefficient for the best subtype has the same direction as the AUROC "
          "(positive where the cluster is higher in the subtype). Ridge weighs each question given all the others, so disagreement is "
          "possible and is not an error.", "",
          "### The shortened list", "",
          f"Lines at the default setting: |rho| >= {r0:g}; best subtype's AUROC at least {d0['auroc_dist']:g} from 0.5 (at or above {0.5 + d0['auroc_dist']:g}, or at or "
          f"below {0.5 - d0['auroc_dist']:g}); at least two members each affirmed on {pc(d0['yes'])} of the images or more; yes/no overlap at least "
          f"{d0['overlap']:g}; summed ridge weight at least {d0['ridge']:g}. {len(short)} of {len(cl)} clusters pass ([shortlist.csv](shortlist.csv), with "
          "every member question in full).", ""]
    for r in short.itertuples():
        L.append(f"- **Cluster {r.cluster}, {r.best_subtype} ({r.direction_in_best_subtype}), AUROC {r.best_auroc:.3f}** (highest in {r.highest_subtype} "
                 f"{r.highest_auroc:.3f}, lowest in {r.lowest_subtype} {r.lowest_auroc:.3f}; overlap {r.yes_no_overlap:.2f} against {r.overlap_expected_if_unrelated:.2f} expected; ridge {r.ridge_total:.2f}): {r.questions.replace(' | ', '; ')}")
    gm = grid
    L += ["", f"Over the grid of lines ({len(gm)} settings; [survivors_grid.csv](survivors_grid.csv)) between {gm.surviving.min()} and {gm.surviving.max()} "
          f"clusters survive (median {gm.surviving.median():.0f}). Holding the other lines at their default:", "",
          "| line varied | values | clusters surviving |", "|---|---|---|"]
    base = {"r_min": r0, "auroc_distance_from_half": d0["auroc_dist"], "yes_rate_two_members": d0["yes"], "yes_no_overlap": d0["overlap"], "ridge_total": d0["ridge"]}
    names = {"r_min": "cut on absolute rho", "auroc_distance_from_half": "AUROC distance from 0.5", "yes_rate_two_members": "yes rate of two members",
             "yes_no_overlap": "yes/no overlap", "ridge_total": "summed ridge weight"}
    for k in base:
        sel = np.ones(len(gm), bool)
        for kk, v in base.items():
            if kk != k:
                sel &= np.isclose(gm[kk], v)
        sub = gm[sel].sort_values(k)
        L.append(f"| {names[k]} | {', '.join(f'{v:g}' for v in sub[k])} | {', '.join(str(v) for v in sub.surviving)} |")
    rr = m["rare"]
    strong = rare[rare.strong]
    L += ["", "### Rarely affirmed questions (\"rare yes\")", "",
          f"Band: answered \"yes\" on at least {rr['min_images']} images but on fewer than {pc(rr['max_share'])} of them (at most {rr['max_images']} of {N}). "
          f"{(rare.kind == 'question').sum()} questions and {(rare.kind == 'cluster').sum()} clusters fall in it ([rare_yes.csv](rare_yes.csv)). "
          f"We call the association strong when at least {pc(rr['partner_inside'])} of the \"yes\" images lie inside an often-affirmed partner and that is "
          f"at least {100 * rr['partner_excess']:.0f} percentage points more than the partner's own share of all images, or when one subtype holds at least "
          f"{pc(rr['subtype_share'])} of the \"yes\" images and at least {rr['subtype_ratio']:g} times its share of all images. "
          f"{len(strong)} are strong by one or both ({int(rare.strong_partner.sum())} by partner, {int(rare.strong_subtype.sum())} by subtype, "
          f"{int((rare.strong_partner & rare.strong_subtype).sum())} by both; those by both are listed first).", "",
          "| question or cluster | yes images | partner (share of its yes inside; partner's share of all images) | top subtype (share of its yes; base share; ratio) |",
          "|---|---|---|---|"]
    md = lambda t, n: (t[:n] + ("..." if len(t) > n else "")).replace(" | ", "; ")
    for r in strong.head(30).itertuples():
        partner = f"{md(r.partner, 130)} ({pc(r.share_of_its_yes_inside_partner)}; {pc(r.partner_share_of_all_images)})" if r.partner else "none"
        L.append(f"| {md(r.question_or_cluster, 200)} | {r.n_yes} | {partner} | {r.top_subtype} ({pc(r.top_subtype_share_of_its_yes)}; "
                 f"{pc(r.top_subtype_base_share, 1)}; {r.top_subtype_ratio_to_base:.1f}) |")
    L += ["", "### Questions that join no cluster", "",
          f"{len(singles)} questions stand alone at |rho| = {r0:g} ([single_questions.csv](single_questions.csv)). The ones furthest from 0.5 for one subtype:", ""]
    for d in sorted(singles, key=lambda d: -d["best_dist"])[:8]:
        L.append(f"- {qtext[d['central']]} {sub_order[d['best']]} ({'higher' if d['best_auroc'] > .5 else 'lower'}), AUROC {d['best_auroc']:.3f}; yes on {pc(d['yes_top'], 1)} of images.")
    L += ["", "## Files", "",
          "- clusters.csv: every cluster at the main cut with all statistics, the ten AUROCs, the ten summed ridge coefficients and the share of each subtype's images that affirm it.",
          "- cluster_members.csv: every member question with its direction, yes rate and own best subtype.",
          "- clusters_all_cuts.csv: the same cluster table at every |rho| cut of the grid.",
          "- overlap_pairs.csv: the ordered pairs behind each cluster's yes/no overlap.",
          "- shortlist.csv, survivors_grid.csv, rare_yes.csv, single_questions.csv, checks.json."]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
