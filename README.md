# qa-dermemb

Dermatology question generation and analysis. Poetry environment `qa-dermemb` (Python 3.11).

Project status, current decisions and plan: [PROJECT.md](PROJECT.md). Running record of findings: [FINDINGS.md](FINDINGS.md).

## Layout

| Folder | Kind | What it holds |
|---|---|---|
| `inputs/questions/` | inputs | Question sets by generation date (`2026-10-08/`, `2026-10-15/`); the pipeline reads `2026-10-15/DermQs_Source-1015FT_Prompt-C_N-500_Negated.csv` and its `_annotations.csv`. Read-only |
| `inputs/prompts/` | inputs | Prompt templates (`<name>_v<N>.txt`). Never edit one in place: save a new version. Each run records the name and content hash of the prompt it used, shown in every report's Runs covered table |
| `inputs/sources/` | inputs | Dermatology reference list and assessment notes behind the questions |
| `inputs/handoff/` | inputs | Original project plan (`HANDOFF_QA-Emb-Derm.md`; not in git) |
| `data/` | inputs | Images and `manifest.csv` (not in git). Read-only |
| `conf/` | code workflow | Pipeline config: `base.yaml` and experiments in `exp/<group>/<ID>.yaml`; plain-language meaning of every ID in `exp/glossary.yaml` |
| `qaemb/` | code workflow | QA-Emb pipeline: stages, answerers, models, reports, the Claude queue |
| `analysis/` | code workflow | Earlier stand-alone analyses: question embeddings + UMAP (`question_embeddings/`), PanDerm image analysis (`image_analysis/`), shared DermLIP loader (`dermlip.py`) |
| `reports/` | reports | One folder per experiment batch (`<date>_<name>/`), index in `reports/README.md`, one row per run in `reports/experiments_log.md` |
| `project_narrative/` | reports | The project told in the order of the paper, one page per version: `index.html` is the current page (validation scores of the 10,000-image ISIC set, stages S19 and S20), `index_v2_isic10k_train.html` the training images of that set (S18) and `index_v1_beta1000.html` the 1,000 beta images (S9); the reports are their supplement |
| `outputs/` | generated | Stage caches, run records, MLflow, the queue (not in git) |
| `infra/` | infrastructure | Environment setup (`setup_derm1m.sh`) and the cron entry for the Claude queue (`crontab.txt`); `pyproject.toml`/`poetry.lock` stay at the root |
| `third_party/` | infrastructure | Derm1M fork fetched by `infra/setup_derm1m.sh` (not in git) |

## Models

| Name | Hugging Face repo | Notes |
|---|---|---|
| `qwen3` | `Qwen/Qwen3-Embedding-8B` | General-purpose SOTA text embedder (`--qwen3-size 0.6B/4B` for smaller) |
| `panderm` | `redlessone/DermLIP_PanDerm-base-w-PubMed-256` | PanDerm-base vision + PubMedBERT text, CLIP-aligned. **Gated**: click "Request access" on the model page (auto-approved). Needs the Derm1M open_clip fork |
| `skingpt` | `yuhos16/SkinGPT-R1` | Qwen2.5-VL-7B + dermatology LoRA, ~17 GB, needs ~18 GB GPU memory. Text embeddings = mean-pooled last hidden layer |

PanDerm itself is image-only; its "text embedding" here is DermLIP's text tower, trained to share PanDerm's image space. The original SkinGPT-4 is not on Hugging Face and its LLM (Llama-2-13b-chat) was frozen, so SkinGPT-R1 is used instead.

## Setup on the Linux workstation

```bash
cd "<project folder>"
poetry install                # creates ./.venv, prompt (qa-dermemb)
infra/setup_derm1m.sh         # clones the Derm1M fork into third_party/ (pinned commit)
hf auth login                 # or export HF_TOKEN
poetry shell
```

## Question coverage (UMAP)

```bash
python analysis/question_embeddings/embed_questions.py     # ~25 GB of downloads on first run
python analysis/question_embeddings/plot_umap.py
```

Outputs in `analysis/question_embeddings/outputs/`:
- `umap_<model>_by_set.png`: one panel per set, highlighted over the others in gray (best view of coverage)
- `umap_<model>.png`, `umap_all.png`: all sets overlaid, per model and side by side
- `umap_coords.csv`: every point with its question text, for looking up clusters

## Image analysis (PanDerm)

```bash
python analysis/image_analysis/panderm_image_analysis.py path/to/images \
    --labels melanoma nevus "basal cell carcinoma" "seborrheic keratosis" \
    --questions inputs/questions/2026-10-08/2026-10-13_binary_dermal_image_questions_A.csv
```

Writes `image_embeddings.npy`, `zero_shot.csv` and `question_relevance.csv` (top-10 most relevant questions per image; relevance, not answers) to `analysis/image_analysis/outputs/`.

DermLIP weights are CC BY-NC-ND 4.0: non-commercial research only, no redistribution.

## QA-Emb pipeline (`qaemb/`)

Interpretable dermoscopy embeddings: Qwen2.5-VL answers yes/no dermatology questions per image (and per
grid patch), P(yes) from the Yes/No logits becomes the feature vector, and linear/MIL classifiers predict
malignant vs benign. Plan and decisions: `inputs/handoff/HANDOFF_QA-Emb-Derm.md`.

```bash
python -m qaemb.run stage=<manifest|prepare|answer|embed|model|all> +exp=[<ID>,...] tag=<text> [key=value ...]
python -m qaemb.run stage=all +exp=[...] dry_run=true          # resolved config + cache hits only
python -m qaemb.report modes <answer_dir> <answer_dir> ...      # timing + agreement between answer modes
python -m qaemb.report cost <answer_dir> --images 1000 --G 4 --questions 1000 --local 466
```

- **Config**: `conf/base.yaml`, experiments in `conf/exp/<group>/<ID>.yaml` (one per group; two IDs from the
  same group are rejected). Any key can be overridden as `key=value`.
- **Caching**: each stage writes to `outputs/qaemb/<stage>/<hash>/`, hash = stage config + upstream hashes +
  stage `VERSION`. Finished stages are skipped; bump `VERSION` in a stage module when its code changes output.
- **Labels**: `label_2c` (malignant 1, benign 0). `label.indeterminate`: `holdout` (default; label -1, answered
  and scored but never fitted or in metrics), `drop`, `benign`, `malignant`.
- **Splits**: grouped by `lesion_id` (no patient ID available), stratified 70/15/15; `D0_smoke10` uses leave-one-out.
- **Questions**: `inputs/questions/2026-10-15/DermQs_Source-1015FT_Prompt-C_N-500_Negated.csv`. Each
  Question ID appears twice: `original = 1` (as written) and `original = 0` (its negated complement). Drafted
  `scope` (local/global/metadata) and `kind` (clinical/artefact) live in the sidecar `..._annotations.csv`,
  keyed by Question ID. The question-set hash covers (ID, original, text) only.
- **Answer modes** (`mode` group): `M_stateless` (one question per sequence), `M_topic` (one prompt per
  original x topic), `M_all` (one prompt per original value). Originals and complements never share a prompt.
- **Pair scores** (S4, per question pair; Po = P(yes | original), Pc = P(yes | complement)):
  `Net_P = Po - Pc` in [-1, 1] (near 0: the same answer to a question and its negation; feature `F_adj`, also
  `F_adj_bin`); `P_w = Po x |Net_P|` (`F_w`); `Directional_Score = (2 Po - 1) x |Net_P|` (`F_dir`);
  `Coherence_Score = (2 Po - 1) x (1 - |incoherence|)` (`F_coh`), with `incoherence = Po + Pc - 1` (< 0: "no" to both).
  Both scores are +1 / -1 for a certain, coherent yes / no and 0 for a contradiction. `F_orig`, `F_orig_bin` use Po
  alone. Older runs stored `p_adj`/`p_w`; reports recompute every score from P(yes), so they read either.
- **Answerers** (`answerer` group): `ANS_qwen7b` (Qwen2.5-VL-7B, P(yes) from logits), `ANS_skingpt_r1` (SkinGPT-R1;
  its reasoning is skipped by starting its reply with `<think></think><answer> Final answer:`, so its next word is
  the answer), `ANS_claude_opus` (Claude Opus 5.5 via the Messages/Batch API, effort low: *stated* P(yes) and
  confidence as forced JSON; needs an API key in `ANTHROPIC_API_KEY`; `claude.use_batch=false` makes direct calls)
  and `ANS_claude_opus_cli` (the same prompts through `claude -p` on a Claude subscription, no API key). Claude is
  not deterministic, so replicates are separate runs: `rep` group `R1`–`R4`. A Claude prompt that does not return
  a numeric answer for every question is retried (`claude.max_attempts`); if it still fails, the run stops.
- **Long Claude runs on the subscription** go through a queue that cron resumes after usage-limit pauses: put one
  command per line in `outputs/qaemb/queue/queue.txt` (e.g. `qaemb.run stage=embed +exp=[…,ANS_claude_opus_cli,…] tag=…`);
  cron runs `python -m qaemb.queue run`. The runner pauses when 5-hour or weekly usage passes `claude_cli.stop_at`
  and continues after the reset; `python -m qaemb.queue status` shows progress. This usage is shared with your
  own Claude Code and claude.ai use.
- **Claude's stated confidence** is kept per version (question and complement).
  `python -m qaemb.report replicates <run_id> …` aggregates replicates; `compare` accepts `A+B+C+D` to average them.
- **Tokens**: every run report has a Tokens section (per run, per image, per question) and writes
  `tokens_by_image.csv` / `tokens_by_question.csv` next to it.
- **Reports**: every run writes `outputs/qaemb/runs/<run_id>/report.md` (what ran, stage outputs, results,
  metrics, top questions, link to `answers_readable.csv`), linked from `reports/experiments_log.md`. Each experiment
  batch gets a write-up in `reports/<date>_<name>/` (tracked in git); index in `reports/README.md`.
- **Run records**: `outputs/qaemb/runs/<run_id>/run_meta.json`, MLflow at `outputs/mlflow.db`
  (`mlflow ui --backend-store-uri sqlite:///outputs/mlflow.db`), one row per run in `reports/experiments_log.md`.
