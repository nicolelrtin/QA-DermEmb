"""Extract PanDerm/DermLIP image embeddings (8,500 train+val) and 120-Q text embeddings (HF offline)."""
import os
os.environ["HF_HUB_OFFLINE"] = "1"

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from analysis.dermlip import encode_texts, load_dermlip, pick_device
from analysis.isic10k_eval import EMBED_DIRS, load_isic10k_train_val


class ImgDataset(Dataset):
    def __init__(self, paths, preprocess):
        self.paths = paths
        self.preprocess = preprocess

    def __len__(self):
        return len(self.paths)

    def __getitem__(self, idx):
        im = Image.open(self.paths[idx]).convert("RGB")
        return self.preprocess(im)


def main():
    out_dir = ROOT / "outputs/qaemb/dermlip_10k"
    out_dir.mkdir(parents=True, exist_ok=True)
    emb_path = out_dir / "embeddings.npz"
    cos_path = out_dir / "dermlip_120q_cosine.npz"

    data = load_isic10k_train_val()
    all_ids = np.array(data["ids_tr"] + data["ids_val"])
    all_paths = data["paths_tr"] + data["paths_val"]
    assert len(all_ids) == 8500
    assert set(data["raw_man"].loc[all_ids, "split"]) == {"train", "val"}

    device = pick_device("cuda:0" if torch.cuda.is_available() else "cpu")
    print(f"Loading DermLIP-PanDerm on {device} (offline)...", flush=True)
    model, preprocess, tokenizer = load_dermlip(device)

    if not emb_path.exists():
        t0 = time.perf_counter()
        ds = ImgDataset(all_paths, preprocess)
        dl = DataLoader(ds, batch_size=64, shuffle=False, num_workers=8, pin_memory=True)
        feats = []
        with torch.no_grad():
            for i, batch in enumerate(dl):
                f = model.encode_image(batch.to(device, non_blocking=True)).float()
                f = torch.nn.functional.normalize(f, dim=-1).cpu().numpy()
                feats.append(f)
                if (i + 1) % 25 == 0:
                    print(f"  batch {i + 1}/{len(dl)} ({time.perf_counter() - t0:.1f}s)", flush=True)
        E_img = np.concatenate(feats, axis=0).astype(np.float32)
        assert E_img.shape == (8500, 512)
        assert not np.isnan(E_img).any()
        np.savez(emb_path, image_ids=all_ids, embeddings=E_img, n_train=7000, n_val=1500)
        print(f"Saved {emb_path}: {E_img.shape} in {time.perf_counter() - t0:.1f}s", flush=True)
    else:
        z = np.load(emb_path, allow_pickle=False)
        E_img = z["embeddings"]
        assert list(z["image_ids"]) == list(all_ids)
        print(f"Loaded cached {emb_path}: {E_img.shape}", flush=True)

    # 120-Q text embeddings & cosine similarity
    qdf = pd.read_parquet(EMBED_DIRS["sonnet"]["train"] / "questions.parquet").set_index("question_id")
    qids = data["qids_120"]
    texts = [str(qdf.loc[q, "question"]) for q in qids]
    E_txt = encode_texts(model, tokenizer, texts, device=device, batch_size=64).numpy().astype(np.float32)
    assert E_txt.shape == (120, 512)
    cos = (E_img @ E_txt.T).astype(np.float32)
    assert cos.shape == (8500, 120) and not np.isnan(cos).any()
    np.savez(cos_path, image_ids=all_ids, question_ids=np.array(qids), text_embeddings=E_txt, cosine=cos)
    print(f"Saved {cos_path}: cosine {cos.shape}, range [{cos.min():.3f}, {cos.max():.3f}]", flush=True)


if __name__ == "__main__":
    main()
