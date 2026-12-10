"""Phase 1 Step 4.3: Time-boxed (<=1 hr) SkinGPT-R1 ~1 tok/s reasoning slowdown profiler & optional 100-img eval."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"

import json
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from omegaconf import OmegaConf
from PIL import Image
from transformers import AutoProcessor, Qwen2_5_VLForConditionalGeneration, StoppingCriteria, StoppingCriteriaList

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import load_isic10k_train_val
from qaemb.models import valscore as vs
from qaemb.stages.s1_prepare import budget_size
from qaemb.stages.s12_vlmfeat import labels, revision


class StopOnTag(StoppingCriteria):
    def __init__(self, tokenizer, stop_str="</answer>", check_every=4):
        self.tok = tokenizer
        self.stop_str = stop_str
        self.check_every = check_every
        self.start_len = None

    def __call__(self, input_ids, scores, **kwargs):
        if self.start_len is None:
            return False
        gen_len = input_ids.shape[1] - self.start_len
        if gen_len < 8 or gen_len % self.check_every != 0:
            return False
        tail = self.tok.decode(input_ids[0, max(self.start_len, input_ids.shape[1] - 24):], skip_special_tokens=False)
        return self.stop_str in tail


def parse_final_answer(text: str, cands: list[str]) -> str | None:
    m = re.search(r"Final\s*Answer\s*:\s*(.*?)(?:</answer>|$)", text, re.I | re.S)
    ans = (m.group(1) if m else text.splitlines()[-1]).strip().strip(".").lower()
    for c in cands:
        if c.lower() == ans:
            return c
    for c in cands:
        if c.lower() in ans:
            return c
    return None


def profile_config(checkpoint, rev, min_px, max_px, attn, im, prompt_txt, cands, c_str):
    t_load = time.perf_counter()
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        checkpoint, revision=rev, dtype=torch.float16, attn_implementation=attn, subfolder="checkpoint"
    ).to("cuda:0").eval()
    proc = AutoProcessor.from_pretrained(
        checkpoint, revision=rev, size={"shortest_edge": min_px, "longest_edge": max_px}, subfolder="checkpoint"
    )
    user = prompt_txt.replace("{candidate_labels}", "\n".join(cands)).rstrip("\n")
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": user}]}]
    full = proc.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    w, h = budget_size(*im.size, max_px, min_px)
    im_r = im.resize((w, h), Image.BICUBIC)
    inputs = proc(text=[full], images=[im_r], return_tensors="pt").to("cuda:0")
    in_len = inputs["input_ids"].shape[1]

    # Measure prefill separately
    torch.cuda.synchronize()
    tp0 = time.perf_counter()
    with torch.no_grad():
        _ = model(**inputs, use_cache=True)
    torch.cuda.synchronize()
    prefill_s = time.perf_counter() - tp0

    stopper = StopOnTag(proc.tokenizer, "</answer>", check_every=4)
    stopper.start_len = in_len
    torch.cuda.synchronize()
    tg0 = time.perf_counter()
    with torch.no_grad():
        out_ids = model.generate(
            **inputs, max_new_tokens=512, do_sample=False, use_cache=True,
            stopping_criteria=StoppingCriteriaList([stopper]),
        )
    torch.cuda.synchronize()
    total_s = time.perf_counter() - tg0
    n_gen = int(out_ids.shape[1] - in_len)
    decode_s = max(total_s - prefill_s, 1e-4)
    tok_s = n_gen / decode_s
    gen_txt = proc.tokenizer.decode(out_ids[0, in_len:], skip_special_tokens=False)
    return {
        "attn": attn,
        "load_s": round(time.perf_counter() - t_load, 2),
        "in_tokens": int(in_len),
        "n_gen_tokens": n_gen,
        "prefill_s": round(prefill_s, 3),
        "total_s": round(total_s, 2),
        "decode_tok_s": round(tok_s, 2),
        "parsed": parse_final_answer(gen_txt, cands),
        "tail": gen_txt[-200:],
    }, model, proc, full


def main():
    t_start = time.perf_counter()
    out_dir = Path(__file__).resolve().parent
    cfg = OmegaConf.load(ROOT / "conf/base.yaml")
    v = cfg.vlmfeat
    rev = revision(v)
    cands = labels(v)
    prompt_txt = (ROOT / "inputs/prompts" / f"{v.prompt}.txt").read_text()

    data = load_isic10k_train_val()
    # Pick 2 smoke val images (1 MEL, 1 NEVUS) - assert 0 test IDs
    classes = data["classes"]
    mel_idx = int(np.where(data["y_val"] == classes.index("malignant melanocytic"))[0][0])
    nev_idx = int(np.where(data["y_val"] == classes.index("benign melanocytic"))[0][0])
    smoke_idxs = [mel_idx, nev_idx]
    assert not (set(data["ids_val"]) & set(data["raw_man"].index[data["raw_man"].split == "test"]))

    profiles = []
    best_model = best_proc = best_full = None
    best_tok_s = 0.0
    for attn in ("sdpa", "eager"):
        im0 = Image.open(data["paths_val"][smoke_idxs[0]]).convert("RGB")
        prof, mdl, prc, full = profile_config(v.checkpoint, rev, v.min_pixels, v.max_pixels, attn, im0, prompt_txt, cands, "")
        profiles.append({"image_id": data["ids_val"][smoke_idxs[0]], **prof})
        print(f"[Profile attn={attn}] in={prof['in_tokens']}, gen={prof['n_gen_tokens']}, total={prof['total_s']}s, decode={prof['decode_tok_s']} tok/s, parsed={prof['parsed']}", flush=True)
        if prof["decode_tok_s"] > best_tok_s:
            best_tok_s = prof["decode_tok_s"]
            best_model, best_proc, best_full = mdl, prc, full
        else:
            del mdl
            torch.cuda.empty_cache()
        if attn == "sdpa" and prof["decode_tok_s"] >= 20.0:
            break  # fast enough already

    # Also test 2nd smoke image on best_model
    im1 = Image.open(data["paths_val"][smoke_idxs[1]]).convert("RGB")
    w, h = budget_size(*im1.size, v.max_pixels, v.min_pixels)
    im1_r = im1.resize((w, h), Image.BICUBIC)
    inputs1 = best_proc(text=[best_full], images=[im1_r], return_tensors="pt").to("cuda:0")
    stopper = StopOnTag(best_proc.tokenizer, "</answer>", check_every=4)
    stopper.start_len = inputs1["input_ids"].shape[1]
    torch.cuda.synchronize()
    tg0 = time.perf_counter()
    with torch.no_grad():
        out1 = best_model.generate(**inputs1, max_new_tokens=512, do_sample=False, use_cache=True, stopping_criteria=StoppingCriteriaList([stopper]))
    torch.cuda.synchronize()
    dt1 = time.perf_counter() - tg0
    ngen1 = int(out1.shape[1] - inputs1["input_ids"].shape[1])
    txt1 = best_proc.tokenizer.decode(out1[0, inputs1["input_ids"].shape[1]:], skip_special_tokens=False)
    profiles.append({"image_id": data["ids_val"][smoke_idxs[1]], "n_gen_tokens": ngen1, "total_s": round(dt1, 2), "decode_tok_s": round(ngen1 / max(dt1, 1e-4), 2), "parsed": parse_final_answer(txt1, cands)})

    fixed = best_tok_s >= 15.0 and dt1 <= 30.0
    summary = {"fixed": fixed, "best_decode_tok_s": best_tok_s, "profiles": profiles}

    if fixed:
        # Run 100 balanced val images (10 per subtype, seed=0) within remaining 1h budget
        rng = np.random.default_rng(0)
        sel_idxs = []
        for k in range(len(classes)):
            pool = np.where(data["y_val"] == k)[0]
            chosen = rng.choice(pool, size=min(10, len(pool)), replace=False)
            sel_idxs.extend(chosen.tolist())
        assert len(sel_idxs) == 100

        cand_to_sub = {c.label: c.subtype for c in v.candidates}
        cand_to_grp = {c.label: c.group for c in v.candidates}
        eval_rows = []
        for idx in sel_idxs:
            if time.perf_counter() - t_start > 3200:
                print("Hit time box limit; stopping 100-img eval early.", flush=True)
                break
            im = Image.open(data["paths_val"][idx]).convert("RGB")
            w, h = budget_size(*im.size, v.max_pixels, v.min_pixels)
            im = im.resize((w, h), Image.BICUBIC)
            inp = best_proc(text=[best_full], images=[im], return_tensors="pt").to("cuda:0")
            st = StopOnTag(best_proc.tokenizer, "</answer>", check_every=4)
            st.start_len = inp["input_ids"].shape[1]
            t0 = time.perf_counter()
            with torch.no_grad():
                oi = best_model.generate(**inp, max_new_tokens=512, do_sample=False, use_cache=True, stopping_criteria=StoppingCriteriaList([st]))
            dt = time.perf_counter() - t0
            gtxt = best_proc.tokenizer.decode(oi[0, inp["input_ids"].shape[1]:], skip_special_tokens=False)
            ans = parse_final_answer(gtxt, cands)
            eval_rows.append({
                "image_id": data["ids_val"][idx],
                "true_10c": classes[data["y_val"][idx]],
                "true_3c": data["g3_val"][idx],
                "pred_label": ans or "",
                "pred_10c": cand_to_sub.get(ans, "") if ans else "",
                "pred_3c": cand_to_grp.get(ans, "") if ans else "",
                "n_gen": int(oi.shape[1] - inp["input_ids"].shape[1]),
                "sec": round(dt, 2),
            })
        edf = pd.DataFrame(eval_rows)
        edf.to_csv(out_dir / "skingpt_reasoning_100val.csv", index=False)
        ok_10 = edf[edf.pred_10c.isin(classes)]
        bacc_10 = float(np.mean([(ok_10.loc[ok_10.true_10c == c, "pred_10c"] == c).mean() if (ok_10.true_10c == c).any() else 0.0 for c in classes]))
        bm = edf[edf.true_3c.isin(["benign", "malignant"])]
        sens_bm = float((bm[bm.true_3c == "malignant"]["pred_3c"] == "malignant").mean())
        spec_bm = float((bm[bm.true_3c == "benign"]["pred_3c"] == "benign").mean())
        summary["eval_100"] = {
            "n": len(edf),
            "parsed_rate": round(float((edf.pred_label != "").mean()), 4),
            "bacc_10c": round(bacc_10, 4),
            "acc_10c": round(float((edf.pred_10c == edf.true_10c).mean()), 4),
            "bm_sens": round(sens_bm, 4),
            "bm_spec": round(spec_bm, 4),
            "mean_sec": round(float(edf.sec.mean()), 2),
        }

    (out_dir / "skingpt_reasoning_summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print("Saved skingpt_reasoning_summary.json:", json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
