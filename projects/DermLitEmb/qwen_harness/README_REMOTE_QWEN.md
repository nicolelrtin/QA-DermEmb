# Remote GPU + Open-Source Qwen Annotation Harness

This harness lets you benchmark open-source Qwen models against the 6 gold-standard `v5` papers and scale to new dermatology papers without using Claude Science.

Both scripts (`run_qwen_pipeline.py` and `benchmark_qwen.py`) use **pure Python 3 standard library** and talk to any OpenAI-compatible `/v1/chat/completions` endpoint (vLLM or Ollama).

---

## 1. Recommended Qwen Models by Remote GPU VRAM

| Remote GPU VRAM | Reader Model | Reviewer / Adjudicator Model | `vllm serve` Flags |
|---|---|---|---|
| **24 GB** (e.g., L4 / RTX 3090 / 4090) | `Qwen/Qwen2.5-32B-Instruct-AWQ` or `Qwen/Qwen3-32B-AWQ` | Same (or stronger API model for review) | `--quantization awq --max-model-len 32768` |
| **48 GB** (e.g., A40 / L40S / A6000) | `Qwen/Qwen2.5-32B-Instruct` or `Qwen/Qwen3-32B` (BF16) | `Qwen/Qwen2.5-72B-Instruct-AWQ` | `--tensor-parallel-size 1 --max-model-len 32768` |
| **80 GB** (e.g., A100-80GB / H100) | `Qwen/Qwen2.5-72B-Instruct-AWQ` / `Qwen/Qwen3-32B` | `Qwen/Qwen2.5-72B-Instruct-AWQ` / `Qwen/Qwen3-235B-A22B-AWQ` | `--tensor-parallel-size 1 --max-model-len 49152` |
| **2x 80 GB** (2x A100/H100) | `Qwen/Qwen2.5-72B-Instruct` (BF16) | `Qwen/Qwen2.5-72B-Instruct` or `Qwen/Qwen3-235B-A22B` | `--tensor-parallel-size 2 --max-model-len 65536` |

*(Minimum viable: 32B AWQ. Smaller 7B–14B models tend to fail exact character-for-character quote matching and nuanced Rule 3/5 distinctions.)*

---

## 2. Launching the Model Server on Your Remote Machine

### Option A: vLLM (recommended for throughput & 32k+ context)
On your remote GPU machine:
```bash
pip install vllm
vllm serve Qwen/Qwen2.5-72B-Instruct-AWQ \
  --host 127.0.0.1 --port 8000 \
  --quantization awq \
  --max-model-len 32768
```

### Option B: Ollama (simplest setup)
```bash
ollama pull qwen2.5:32b
OLLAMA_HOST=127.0.0.1:8000 ollama serve
```
*(Note: increase Ollama `num_ctx` to `32768` in model params so long papers like Garbe 2025 are not truncated.)*

---

## 3. Running from VS Code Remote Tunnel or Local Mac

### Mode A — Run everything directly on the remote machine (easiest)
Since you already connected VS Code to GitHub/remote via **VS Code Remote Tunnel**:
1. Open the remote repo in VS Code (`git clone` or `git pull` on the remote box).
2. Run `vllm serve ...` in terminal 1.
3. In terminal 2 on the remote box, run the pipeline directly against `http://localhost:8000/v1`:
   ```bash
   python3 extract_text.py
   python3 qwen_harness/run_qwen_pipeline.py \
     --base-url http://localhost:8000/v1 \
     --reader-model Qwen/Qwen2.5-72B-Instruct-AWQ \
     --out-version qwen_v5
   ```

### Mode B — Forward the remote port to your Mac
Keep the files on your Mac and borrow remote GPU inference via SSH port forwarding:
```bash
# On Mac Terminal 1 (keep open):
ssh -N -L 8000:127.0.0.1:8000 <user>@<remote-gpu-host>

# On Mac Terminal 2 (inside DermLitEmb):
python3 qwen_harness/run_qwen_pipeline.py \
  --base-url http://localhost:8000/v1 \
  --reader-model Qwen/Qwen2.5-72B-Instruct-AWQ \
  --out-version qwen_v5
```

---

## 4. Benchmark Against v5 Gold & Go/No-Go Thresholds

Evaluate the Qwen output across all 6 gold papers:
```bash
python3 qwen_harness/benchmark_qwen.py \
  --gold v5 \
  --candidate qwen_v5 \
  --out qwen_harness/BENCHMARK_REPORT.md
```

**Go / No-Go Criteria Before Bulk Scaling:**
- **Mechanical pass rate (`check_records.py`):** **100%** (6/6 papers pass after up to 2 auto-retries)
- **`k/n` exact match on Lallas Table 2:** **>= 90%** (ideally >= 95%)
- **Canonical feature F1 (macro avg across 6 papers):** **>= 80%**
- **`occurrence` / `how_seen` agreement on matched features:** **>= 85%**
- **Escalations (`REVIEW_EXCEPTIONS.md`):** **<= 2 items/paper**

If Qwen passes Reader checks well (>= 80% F1) on 32B/72B, or if Qwen Reader misses subtle edge cases, run a **hybrid stack**: **Qwen Reader** (cheap bulk pass + `check_records.py` retry loop) + **strong 72B/frontier Reviewer**.
