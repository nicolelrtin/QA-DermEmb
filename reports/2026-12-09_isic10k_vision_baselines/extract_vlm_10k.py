"""Extract VLM img_L0 and img_L28 embeddings (8,500 train+val) for Qwen2.5-VL-7B or SkinGPT-R1 (HF offline)."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"

import argparse
import sys
import time
from pathlib import Path

import numpy as np
import torch
from omegaconf import OmegaConf
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.isic10k_eval import load_isic10k_train_val
from qaemb.answerers.qwen_vl import QwenVL
from qaemb.stages.s1_prepare import budget_size
from qaemb.stages.s12_vlmfeat import labels, revision


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["qwen2.5-vl-7b", "skingpt-r1"], required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--shard-size", type=int, default=200)
    ap.add_argument("--limit", type=int, default=0, help="Optional limit for timing smoke test")
    args = ap.parse_args()

    cfg = OmegaConf.load(ROOT / "conf/base.yaml")
    v = cfg.vlmfeat
    if args.model == "qwen2.5-vl-7b":
        v = OmegaConf.merge(v, {
            "id": "qwen2.5-vl-7b",
            "checkpoint": "Qwen/Qwen2.5-VL-7B-Instruct",
            "subfolder": None,
            "answer_prefix": "",
        })
    v.device = args.device

    data = load_isic10k_train_val()
    all_ids = data["ids_tr"] + data["ids_val"]
    all_paths = data["paths_tr"] + data["paths_val"]
    if args.limit > 0:
        all_ids = all_ids[: args.limit]
        all_paths = all_paths[: args.limit]
    assert not (set(all_ids) & set(data["raw_man"].index[data["raw_man"].split == "test"]))

    out_dir = ROOT / "outputs/qaemb/vlmfeat_10k" / args.model
    shard_dir = out_dir / "shards"
    shard_dir.mkdir(parents=True, exist_ok=True)
    final_path = out_dir / "embeddings.npz"
    if final_path.exists() and args.limit == 0:
        z = np.load(final_path, allow_pickle=False)
        if len(z["image_ids"]) == len(all_ids):
            print(f"Already extracted: {final_path}")
            return

    acfg = OmegaConf.merge(cfg.answerer, {k: v[k] for k in ("checkpoint", "subfolder", "revision", "dtype", "attn", "device")})
    rev = revision(v)
    print(f"[{args.model}] Loading on {args.device} rev={rev}...", flush=True)
    model = QwenVL(acfg, rev, v.max_pixels, v.min_pixels)

    prompt_txt = (ROOT / "inputs/prompts" / f"{v.prompt}.txt").read_text()
    user = prompt_txt.replace("{candidate_labels}", "\n".join(labels(v))).rstrip("\n")
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": user}]}]
    full_prompt = model.processor.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True) + str(v.answer_prefix or "")

    layers = [0, 28]
    n = len(all_ids)
    for s0 in range(0, n, args.shard_size):
        s1 = min(n, s0 + args.shard_size)
        spath = shard_dir / f"{s0:05d}.npz"
        if spath.exists():
            continue
        t0 = time.perf_counter()
        l0_list, l28_list = [], []
        for idx in range(s0, s1):
            im = Image.open(all_paths[idx]).convert("RGB")
            w, h = budget_size(*im.size, v.max_pixels, v.min_pixels)
            if im.size != (w, h):
                im = im.resize((w, h), Image.BICUBIC)
            _, _, hs, _ = model.prefill_hidden(im, full_prompt, layers, use_cache=False)
            l0_list.append(hs[0][0].numpy())
            l28_list.append(hs[28][0].numpy())
        dt = time.perf_counter() - t0
        tmp = spath.with_suffix(".tmp.npz")
        np.savez(
            tmp,
            image_ids=np.array(all_ids[s0:s1]),
            img_L0=np.stack(l0_list).astype(np.float32),
            img_L28=np.stack(l28_list).astype(np.float32),
        )
        tmp.rename(spath)
        print(f"[{args.model}] shard {s0+1}-{s1}/{n}: {dt/(s1-s0):.3f} s/img ({dt:.1f}s)", flush=True)
        torch.cuda.empty_cache()

    if args.limit > 0:
        return

    parts = [np.load(p, allow_pickle=False) for p in sorted(shard_dir.glob("[0-9]*.npz"))]
    got_ids = np.concatenate([p["image_ids"] for p in parts])
    assert list(got_ids) == all_ids, "Shard mismatch!"
    E0 = np.concatenate([p["img_L0"] for p in parts], axis=0).astype(np.float32)
    E28 = np.concatenate([p["img_L28"] for p in parts], axis=0).astype(np.float32)
    assert E0.shape == (8500, 3584) and E28.shape == (8500, 3584)
    assert not np.isnan(E0).any() and not np.isnan(E28).any()
    np.savez(final_path, image_ids=got_ids, img_L0=E0, img_L28=E28)
    print(f"[{args.model}] Saved {final_path}: img_L0={E0.shape}, img_L28={E28.shape}", flush=True)


if __name__ == "__main__":
    main()
