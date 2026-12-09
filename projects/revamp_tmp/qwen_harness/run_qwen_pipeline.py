"""Orchestrate Qwen Reader -> mechanical check retry -> Adversarial Reviewer -> apply_review -> check_records.

Pure Python 3 standard library only (uses urllib.request against any OpenAI-compatible
/v1/chat/completions endpoint such as vLLM or Ollama).

Example:
    python3 qwen_harness/run_qwen_pipeline.py \
      --base-url http://localhost:8000/v1 \
      --reader-model Qwen/Qwen2.5-72B-Instruct-AWQ \
      --out-version qwen_v5
"""
import argparse
import csv
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SKILL_DIR = HERE / "skill" / "lesion-record-annotation"
sys.path.insert(0, str(HERE))

import check_records as cr  # noqa: E402
from versions import papers as list_papers  # noqa: E402


def chat_completion(base_url, api_key, model, system_prompt, user_prompt, temperature=0.0, timeout=300):
    url = base_url.rstrip("/") + "/chat/completions"
    payload = json.dumps({
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": temperature,
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    dt = round(time.time() - t0, 2)
    msg = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return msg, dt, usage


def extract_fenced_csv(text, label):
    """Extract content from ```csv:<label> ... ``` or ```<label> ... ``` blocks."""
    patterns = [
        rf"```(?:csv:)?{re.escape(label)}\s*\n(.*?)```",
        rf"```{re.escape(label)}\s*\n(.*?)```",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.S | re.I)
        if m:
            return m.group(1).strip() + "\n"
    raise ValueError(f"Missing fenced block for {label}")


def validate_csv_text(raw_csv, expected_cols):
    lines = raw_csv.strip().splitlines()
    if not lines:
        return False, "Empty CSV output"
    reader = csv.DictReader(lines)
    if reader.fieldnames != expected_cols:
        return False, f"Column mismatch: got {reader.fieldnames}, expected {expected_cols}"
    return True, ""


def load_paper_bundle(paper_id):
    text_dir = HERE / "text"
    txt_path = text_dir / f"{paper_id}.txt"
    tbl_path = text_dir / f"{paper_id}.tables.txt"
    log_path = text_dir / f"{paper_id}.extract_log.csv"
    if not txt_path.exists():
        raise FileNotFoundError(f"Missing {txt_path}. Run extract_text.py first.")
    bundle = f"## paper_id: {paper_id}\n\n"
    if log_path.exists():
        bundle += f"### {log_path.name}\n```csv\n{log_path.read_text(encoding='utf-8')}\n```\n\n"
    bundle += f"### {txt_path.name}\n```text\n{txt_path.read_text(encoding='utf-8')}\n```\n\n"
    if tbl_path.exists():
        bundle += f"### {tbl_path.name}\n```text\n{tbl_path.read_text(encoding='utf-8')}\n```\n"
    return bundle


def run_cmd(args):
    p = subprocess.run([sys.executable] + args, cwd=str(HERE), capture_output=True, text=True)
    return p.returncode, p.stdout, p.stderr


def process_paper(paper_id, args, skill_md, reviewer_md, class_map_csv):
    ver_dir = HERE / "annotations" / paper_id / args.out_version
    reader_dir = ver_dir / "process" / "reader"
    review_dir = ver_dir / "process" / "review"
    reader_dir.mkdir(parents=True, exist_ok=True)
    review_dir.mkdir(parents=True, exist_ok=True)

    bundle = load_paper_bundle(paper_id)
    tel = {"paper_id": paper_id, "steps": [], "reader_passed": False, "final_passed": False}

    # --- Stage 1: Reader (+ retry loop against check_records.py) ---
    reader_sys = (
        "You are a careful dermatology literature annotation reader. Follow SKILL.md strictly.\n"
        "Output ONLY three fenced blocks:\n"
        "1) ```csv:records.csv\n...\n```\n"
        "2) ```csv:notes.csv\n...\n```\n"
        "3) ```markdown:reading_report.md\n...\n```\n"
        "Quotes MUST be exact character-for-character substrings from the provided text or tables.txt.\n"
        "Use class_map.csv for the `class` column. Do not invent quotes or columns."
    )
    reader_user = (
        f"# SKILL.md\n{skill_md}\n\n"
        f"# class_map.csv\n```csv\n{class_map_csv}\n```\n\n"
        f"# PAPER INPUTS\n{bundle}"
    )

    feedback = ""
    for attempt in range(1, args.max_retries + 2):
        prompt = reader_user if not feedback else f"{reader_user}\n\n# MECHANICAL ERRORS TO FIX (Attempt {attempt})\n{feedback}"
        raw_out, dt, usage = chat_completion(args.base_url, args.api_key, args.reader_model, reader_sys, prompt)
        tel["steps"].append({"stage": "reader", "attempt": attempt, "latency_s": dt, "usage": usage})

        try:
            rec_csv = extract_fenced_csv(raw_out, "records.csv")
            note_csv = extract_fenced_csv(raw_out, "notes.csv")
            ok_r, err_r = validate_csv_text(rec_csv, cr.RECORD_COLS)
            ok_n, err_n = validate_csv_text(note_csv, cr.NOTE_COLS)
            if not (ok_r and ok_n):
                feedback = f"CSV format error:\nrecords.csv: {err_r}\nnotes.csv: {err_n}"
                continue
        except ValueError as e:
            feedback = f"Output parsing error: {e}. Return fenced ```csv:records.csv``` and ```csv:notes.csv``` blocks."
            continue

        (reader_dir / "records.csv").write_text(rec_csv, encoding="utf-8")
        (reader_dir / "notes.csv").write_text(note_csv, encoding="utf-8")
        try:
            rep_md = extract_fenced_csv(raw_out, "reading_report.md")
            (reader_dir / "reading_report.md").write_text(rep_md, encoding="utf-8")
        except ValueError:
            pass

        rc, out, err = run_cmd(["check_records.py", "--stage", "reader", "--version", args.out_version, paper_id])
        if rc == 0:
            tel["reader_passed"] = True
            break
        feedback = f"check_records.py failed with:\n{out}\n{err}\nFix every error and output full corrected CSV blocks."

    if not tel["reader_passed"]:
        return tel

    # --- Stage 2: Fresh-context Adversarial Reviewer ---
    rev_model = args.reviewer_model or args.reader_model
    rev_sys = (
        "You are a strict, fresh-context adversarial QA reviewer. Follow REVIEWER.md and SKILL.md.\n"
        "Output fenced blocks:\n"
        "1) ```csv:verdicts.csv\n...\n``` (required, columns: id,verdict,passage_found,fix,rule,category,reason)\n"
        "2) ```csv:additions.csv\n...\n``` (optional if missed items exist)\n"
        "3) ```markdown:review_report.md\n...\n```"
    )
    rec_text = (reader_dir / "records.csv").read_text(encoding="utf-8")
    note_text = (reader_dir / "notes.csv").read_text(encoding="utf-8")
    rev_user = (
        f"# SKILL.md\n{skill_md}\n\n"
        f"# REVIEWER.md\n{reviewer_md}\n\n"
        f"# class_map.csv\n```csv\n{class_map_csv}\n```\n\n"
        f"# READER RECORDS\n```csv\n{rec_text}\n```\n\n"
        f"# READER NOTES\n```csv\n{note_text}\n```\n\n"
        f"# PAPER INPUTS\n{bundle}"
    )
    raw_rev, dt_rev, usage_rev = chat_completion(args.base_url, args.api_key, rev_model, rev_sys, rev_user)
    tel["steps"].append({"stage": "reviewer", "latency_s": dt_rev, "usage": usage_rev})

    verdicts_csv = extract_fenced_csv(raw_rev, "verdicts.csv")
    (review_dir / "verdicts.csv").write_text(verdicts_csv, encoding="utf-8")
    try:
        adds_csv = extract_fenced_csv(raw_rev, "additions.csv")
        if len(adds_csv.strip().splitlines()) > 1:
            (review_dir / "additions.csv").write_text(adds_csv, encoding="utf-8")
    except ValueError:
        pass
    try:
        rev_rep = extract_fenced_csv(raw_rev, "review_report.md")
        (review_dir / "review_report.md").write_text(rev_rep, encoding="utf-8")
    except ValueError:
        pass

    rc_app, out_app, err_app = run_cmd(["apply_review.py", "--version", args.out_version, paper_id])
    rc_chk, out_chk, err_chk = run_cmd(["check_records.py", "--version", args.out_version, paper_id])
    tel["apply_rc"] = rc_app
    tel["final_passed"] = (rc_chk == 0)
    if rc_chk != 0:
        tel["final_errors"] = f"{out_chk}\n{err_chk}".strip()
    return tel


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--base-url", default="http://localhost:8000/v1", help="OpenAI-compatible API base URL")
    ap.add_argument("--api-key", default="EMPTY", help="API key (default EMPTY for local vLLM/Ollama)")
    ap.add_argument("--reader-model", required=True, help="Model ID for Reader pass")
    ap.add_argument("--reviewer-model", default="", help="Model ID for Reviewer pass (default: same as reader)")
    ap.add_argument("--out-version", default="qwen_v5", help="Output annotation subfolder (default: qwen_v5)")
    ap.add_argument("--max-retries", type=int, default=2, help="Mechanical check repair retries for Reader")
    ap.add_argument("--log", default="qwen_harness/run_log.json", help="Telemetry output JSON path")
    ap.add_argument("papers", nargs="*", help="Paper IDs (default: all in annotations/)")
    args = ap.parse_args()

    skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    reviewer_md = (SKILL_DIR / "REVIEWER.md").read_text(encoding="utf-8")
    class_map_csv = (SKILL_DIR / "class_map.csv").read_text(encoding="utf-8")

    target_papers = [p.name for p in list_papers(args.papers)]
    results = []
    for pid in target_papers:
        print(f"=== Running Qwen pipeline on {pid} -> {args.out_version} ===")
        try:
            res = process_paper(pid, args, skill_md, reviewer_md, class_map_csv)
        except (urllib.error.URLError, TimeoutError, Exception) as e:
            res = {"paper_id": pid, "error": str(e), "reader_passed": False, "final_passed": False}
        results.append(res)
        print(f"  reader_passed={res.get('reader_passed')} final_passed={res.get('final_passed')}")

    log_path = HERE / args.log
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps({"config": vars(args), "results": results}, indent=2) + "\n", encoding="utf-8")
    passed = sum(1 for r in results if r.get("final_passed"))
    print(f"\nDone: {passed}/{len(results)} passed final check. Telemetry -> {log_path}")
    sys.exit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
