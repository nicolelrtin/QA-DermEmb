"""QA-Emb pipeline CLI.

  python -m qaemb.run stage=<stage|all> +exp=[<ID>,<ID>,...] tag=<free_text> [key=value ...]
  python -m qaemb.run stage=all +exp=[...] dry_run=true      # resolved config + cache hits, runs nothing

Stages: manifest -> prepare -> answer -> embed -> model | classify -> importance; tune (penalty curves, after classify); explore (answer structure and interactive page); ridge (main model, leakage-controlled, final models); subtypes (10-subtype detail, naevus against melanoma); vlmfeat (SkinGPT-R1 embeddings and candidate-label diagnosis, GPU); bench (ridge on the questions against SkinGPT-R1, same folds); thresholds (P(malignant) cutoffs chosen in the training split, and a sweep of fixed cutoffs); qclusters (questions answered alike at a minimum correlation, and whether that reflects the images or the prompts); dxclusters (which clusters of questions distinguish the ten subtypes: one-versus-rest AUROC, summed ridge weight, how often the questions are affirmed, a shortened list; training images only); trainpage (the versioned page on the training images of the 10,000-image set, with the comparison of the three answering models); valscore (everything fixed on the training images written down, then the validation images scored once, with bootstrap intervals over patients); skintone (case study 1: the frozen models by recorded Fitzpatrick skin type, a false-alarm stress test on benign images of darker skin from the ISIC Archive, and a tone estimate from the image checked against the recorded type; post hoc, nothing refitted); valpage (the page of the validation scores, the current project_narrative/index.html); litprofiles (the literature's features of each subtype, a short list for dermatologist review, and their overlap between subtypes; needs no images); ddi (the frozen models of a local answering model on Stanford's Diverse Dermatology Images, by skin tone group; restricted data kept outside the repository, only aggregate tables are written into it); toneread (Sonnet's answers to the eight skin tone questions on the training and validation images, against the recorded Fitzpatrick type and by kind of image; no model is scored). Asking for a stage runs its upstream chain
(classify with classify.synthetic set needs only the manifest);
stages whose content-addressed output dir is already complete are skipped.
"""
import importlib
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

from omegaconf import OmegaConf

from .config import ROOT, compose, parse_cli, rel, stable_hash

ORDER = ["manifest", "prepare", "answer", "embed", "model", "classify", "importance", "tune", "ridge", "vlmfeat", "bench", "subtypes", "thresholds", "qclusters", "dxclusters", "explore", "trainpage", "valscore", "skintone", "valpage", "litprofiles", "ddi", "toneread"]
MODULES = {
    "manifest": "qaemb.stages.s0_manifest",
    "prepare": "qaemb.stages.s1_prepare",
    "answer": "qaemb.stages.s2_answer",
    "embed": "qaemb.stages.s4_embed",
    "model": "qaemb.stages.s5_model",
    "classify": "qaemb.stages.s6_classify",
    "importance": "qaemb.stages.s7_importance",
    "tune": "qaemb.stages.s8_tune",
    "explore": "qaemb.stages.s9_explore",
    "ridge": "qaemb.stages.s10_ridge",
    "vlmfeat": "qaemb.stages.s12_vlmfeat",
    "bench": "qaemb.stages.s13_bench",
    "subtypes": "qaemb.stages.s11_subtypes",
    "thresholds": "qaemb.stages.s14_thresholds",
    "qclusters": "qaemb.stages.s15_qclusters",
    "dxclusters": "qaemb.stages.s17_dxclusters",
    "trainpage": "qaemb.stages.s18_trainpage",
    "valscore": "qaemb.stages.s19_valscore",
    "skintone": "qaemb.stages.s21_skintone",
    "valpage": "qaemb.stages.s20_valpage",
    "litprofiles": "qaemb.stages.s16_litprofiles",
    "ddi": "qaemb.stages.s22_ddi",
    "toneread": "qaemb.stages.s23_toneread",
}
DONE = "_DONE"
os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")


class Context:
    """Lazily resolved values shared by stages (question set, model revision, run id)."""

    def __init__(self, cfg, run_id: str):
        self.cfg, self.run_id = cfg, run_id
        self._questions = None
        self._revision = None
        self.stage_dirs: dict[str, Path] = {}
        self.stage_hashes: dict[str, str] = {}

    @property
    def questions(self):
        if self._questions is None:
            from .questions import load_questions

            self._questions = load_questions(self.cfg.questions)
        return self._questions

    @property
    def qset_hash(self) -> str:
        from .questions import qset_hash

        return qset_hash(self.questions)

    @property
    def answerer_revision(self) -> str:
        if self._revision is None:
            from huggingface_hub import snapshot_download

            a = self.cfg.answerer
            if a.backend in ("anthropic", "claude_cli"):  # API models are versioned by their ID
                self._revision = self.cfg.claude.model
                return self._revision
            kw = {"allow_patterns": [f"{a.subfolder}/*"], "ignore_patterns": ["*.ipynb_checkpoints*"]} if a.subfolder else {}
            try:
                path = snapshot_download(a.checkpoint, revision=a.revision, local_files_only=True, **kw)
            except Exception:
                path = snapshot_download(a.checkpoint, revision=a.revision, **kw)
            self._revision = Path(path).name
        return self._revision


def upstream_of(mod, cfg) -> list[str]:
    """A stage's inputs: its upstream(cfg) when it depends on the config, else its UPSTREAM list."""
    return list(mod.upstream(cfg)) if hasattr(mod, "upstream") else list(mod.UPSTREAM)


def stage_chain(target: str, cfg) -> list[str]:
    """The target and everything it needs, in pipeline order. 'all' = the original chain up to model."""
    if target == "all":
        return ORDER[: ORDER.index("model") + 1]
    if target not in ORDER:
        raise SystemExit(f"Unknown stage {target!r}; choose from {ORDER + ['all']}")
    need, todo = set(), [target]
    while todo:
        name = todo.pop()
        if name not in need:
            need.add(name)
            todo += upstream_of(importlib.import_module(MODULES[name]), cfg)
    return [n for n in ORDER if n in need]


def resolve(cfg, ctx: Context, chain: list[str]) -> dict:
    out_root = ROOT / cfg.paths.out_root
    modules = {}
    for name in chain:
        mod = importlib.import_module(MODULES[name])
        up = {u: ctx.stage_hashes[u] for u in upstream_of(mod, cfg)}
        h = stable_hash({"stage": name, "version": getattr(mod, "VERSION", 1), "key": mod.key(cfg, ctx), "upstream": up})
        ctx.stage_hashes[name] = h
        ctx.stage_dirs[name] = out_root / name / h
        modules[name] = mod
    return modules


def versions() -> dict:
    out = {"python": sys.version.split()[0]}
    for pkg in ["torch", "transformers", "numpy", "pandas", "sklearn", "omegaconf", "mlflow", "PIL", "pyarrow"]:
        try:
            out[pkg] = importlib.import_module(pkg).__version__
        except Exception:
            pass
    return out


def gpu_info() -> dict:
    try:
        import torch

        if torch.cuda.is_available():
            return {"gpu_name": torch.cuda.get_device_name(0), "cuda": torch.version.cuda}
    except Exception:
        pass
    return {"gpu_name": None}


def git_state() -> dict:
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()

    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain", "--untracked-files=no"))}


RESTRICTED_STAGES = ("manifest", "prepare", "answer", "embed", "ddi")


def check_restricted(cfg) -> None:
    """Data under a use agreement that forbids passing it on (data.restricted, e.g. D6_ddi): only a model run on this
    machine may answer, every stage output stays outside the repository, and only the stages that keep to this run."""
    if not cfg.data.get("restricted"):
        return
    if cfg.answerer.backend != "qwen_vl":
        raise SystemExit(f"{cfg.data.name} is restricted data: it may be answered by a local model only, not by {cfg.answerer.backend}")
    if (ROOT / cfg.paths.out_root).resolve().is_relative_to(ROOT):
        raise SystemExit(f"{cfg.data.name} is restricted data: paths.out_root must lie outside the repository")
    if cfg.stage not in RESTRICTED_STAGES:
        raise SystemExit(f"{cfg.data.name} is restricted data: only the stages {', '.join(RESTRICTED_STAGES)} run on it")
    os.environ.pop("ANTHROPIC_API_KEY", None)


def main(argv: list[str] | None = None) -> None:
    exp_ids, overrides = parse_cli(sys.argv[1:] if argv is None else argv)
    cfg = compose(exp_ids, overrides)
    check_restricted(cfg)
    chain = stage_chain(cfg.stage, cfg)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + (f"_{cfg.tag}" if cfg.tag else "")
    ctx = Context(cfg, run_id)
    modules = resolve(cfg, ctx, chain)

    status = {n: ("cached" if (ctx.stage_dirs[n] / DONE).exists() else "to run") for n in chain}
    print(f"run {run_id}  exp={dict(cfg.exp)}")
    for n in chain:
        print(f"  {n:9s} {ctx.stage_hashes[n]}  {status[n]:7s}  {rel(ctx.stage_dirs[n])}")
    if cfg.dry_run:
        print(OmegaConf.to_yaml(cfg))
        return

    import random

    import numpy as np

    random.seed(cfg.seed)
    np.random.seed(cfg.seed)
    try:
        import torch

        torch.manual_seed(cfg.seed)
    except ImportError:
        pass

    t0 = time.time()
    summaries = {}
    for name in chain:
        out = ctx.stage_dirs[name]
        if (out / DONE).exists():
            meta = out / "stage_meta.json"
            summaries[name] = json.loads(meta.read_text()).get("summary", {}) if meta.exists() else {}
            continue
        out.mkdir(parents=True, exist_ok=True)
        print(f"[{name}] -> {rel(out)}")
        ts = time.time()
        inputs = {u: ctx.stage_dirs[u] for u in upstream_of(modules[name], cfg)}
        summary = modules[name].run(cfg, out, inputs, ctx) or {}
        stage_meta = {
            "stage": name, "hash": ctx.stage_hashes[name], "key": modules[name].key(cfg, ctx),
            "upstream": {u: ctx.stage_hashes[u] for u in upstream_of(modules[name], cfg)},
            "run_id": run_id, "wall_s": round(time.time() - ts, 2), "summary": summary,
        }
        (out / "stage_meta.json").write_text(json.dumps(stage_meta, indent=2, default=str))
        (out / DONE).touch()
        summaries[name] = summary

    write_run_meta(cfg, ctx, chain, summaries, time.time() - t0, status)


def write_run_meta(cfg, ctx: Context, chain: list[str], summaries: dict, wall_s: float, status: dict) -> None:
    resolved = OmegaConf.to_container(cfg, resolve=True)
    meta = {
        "run_id": ctx.run_id,
        "experiments": dict(cfg.exp),
        "stages": chain,
        "stage_hashes": ctx.stage_hashes,
        "stage_dirs": {k: rel(v) for k, v in ctx.stage_dirs.items()},
        "config": resolved,
        "data_provenance": resolved["data"]["provenance"],
        "seed": cfg.seed,
        "versions": versions(),
        **gpu_info(),
        "git": git_state(),
        "wall_s": round(wall_s, 2),
        "summaries": summaries,
    }
    if "answer" in chain:
        meta["answerer"] = {"checkpoint": cfg.answerer.checkpoint, "revision": ctx.answerer_revision,
                            "dtype": cfg.answerer.dtype, "attn": cfg.answerer.attn}
        meta["prompts"] = summaries.get("answer", {}).get("prompts")
    if any(s in chain for s in ("answer", "embed", "model", "classify", "importance", "tune", "explore", "ridge", "subtypes", "bench", "thresholds", "qclusters", "dxclusters", "trainpage", "valscore", "skintone", "valpage", "ddi")):
        meta["question_set"] = {"hash": ctx.qset_hash, "count": len(ctx.questions), "csv": cfg.questions.csv}

    run_dir = ROOT / cfg.paths.out_root / "runs" / ctx.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "run_meta.json").write_text(json.dumps(meta, indent=2, default=str))
    from .docs import write_run_report

    report = write_run_report(meta, status, run_dir)
    log_mlflow(cfg, meta, summaries)
    log_markdown(cfg, meta, summaries, report)
    print(f"report   -> {rel(report)}")


def _flat(d: dict, prefix: str = "") -> dict:
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flat(v, key + "."))
        else:
            out[key] = v
    return out


def log_mlflow(cfg, meta: dict, summaries: dict) -> None:
    import mlflow

    (ROOT / cfg.paths.mlflow_artifacts).mkdir(parents=True, exist_ok=True)
    mlflow.set_tracking_uri(cfg.paths.mlflow_uri.replace("sqlite:///", f"sqlite:///{ROOT}/"))
    name = "qaemb"
    if mlflow.get_experiment_by_name(name) is None:
        mlflow.create_experiment(name, artifact_location=(ROOT / cfg.paths.mlflow_artifacts).as_uri())
    mlflow.set_experiment(name)
    with mlflow.start_run(run_name=meta["run_id"]):
        mlflow.set_tags({"experiments": ",".join(meta["experiments"].values()), "tag": cfg.tag,
                         **{f"hash.{k}": v for k, v in meta["stage_hashes"].items()}})
        params = {k: str(v)[:500] for k, v in _flat(meta["config"]).items()}
        mlflow.log_params(params)
        metrics = {f"{s}.{k}": v for s, summ in summaries.items() for k, v in _flat(summ).items()
                   if isinstance(v, (int, float)) and not isinstance(v, bool)}
        if metrics:
            mlflow.log_metrics(metrics)


def log_markdown(cfg, meta: dict, summaries: dict, report: Path) -> None:
    path = ROOT / cfg.paths.experiments_log
    if not path.exists():
        path.write_text("# Experiments log\n\n| run_id | experiments | stage hashes | key metric | notes |\n|---|---|---|---|---|\n")
    hashes = " ".join(f"{k[:3]}:{v[:6]}" for k, v in meta["stage_hashes"].items())
    key = summaries.get("toneread", {}).get("key_metric") or summaries.get("ddi", {}).get("key_metric") or summaries.get("valpage", {}).get("key_metric") or summaries.get("skintone", {}).get("key_metric") or summaries.get("valscore", {}).get("key_metric") or summaries.get("trainpage", {}).get("key_metric") or summaries.get("dxclusters", {}).get("key_metric") or summaries.get("litprofiles", {}).get("key_metric") or summaries.get("bench", {}).get("key_metric") or summaries.get("subtypes", {}).get("key_metric") or summaries.get("ridge", {}).get("key_metric") or summaries.get("explore", {}).get("key_metric") or summaries.get("tune", {}).get("key_metric") or summaries.get("importance", {}).get("key_metric") or summaries.get("classify", {}).get("key_metric") or summaries.get("model", {}).get("key_metric") or summaries.get("answer", {}).get("key_metric") or ""
    exps = ",".join(meta["experiments"].values())
    with open(path, "a") as f:
        link = Path(os.path.relpath(report, path.parent)).as_posix().replace(" ", "%20")
        f.write(f"| [{meta['run_id']}]({link}) | {exps} | {hashes} | {key} | {cfg.tag} |\n")


if __name__ == "__main__":
    main()
