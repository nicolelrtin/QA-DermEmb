"""Images of the 10,000-image ISIC set whose patient also has images in a split the models are trained or tuned on.

The set (data/isic_10class_10000, built by the lab on 2026-11-22) is split by lesion, not by patient, so a patient can
have lesions in train and in val or test. Such images would make a held-out score optimistic, so they are set aside
(decided 2026-11-29 for val; data.exclude in conf/exp/data/D4_isic10k_val.yaml). Only images with an ISIC patient_id can
be checked (about half); the rest are listed nowhere.
  test: patients shared with train or val.   val: patients shared with train.

  python -m qaemb.isic_splits data/isic_10class_10000 --split test --out inputs/splits/isic10k_test_shared_patients.csv
  python -m qaemb.isic_splits data/isic_10class_10000 --split val  --out inputs/splits/isic10k_val_shared_patients.csv
"""
import argparse
from pathlib import Path

import pandas as pd

OTHERS = {"test": ("train", "val"), "val": ("train",)}


def shared_patients(root: Path, split: str = "test") -> pd.DataFrame:
    m = pd.read_csv(root / "manifest.csv", dtype=str, keep_default_na=False)
    p = m[m.patient_id != ""]
    beta = set(p[p.in_set_1000 == "1"].patient_id)
    t = p[p.split == split].copy()
    ncols = []
    for s in OTHERS[split]:
        c = f"n_{s}_images_same_patient"
        t[c] = t.patient_id.map(p[p.split == s].groupby("patient_id").size()).fillna(0).astype(int)
        ncols.append(c)
    t["patient_in_beta_1000"] = t.patient_id.isin(beta).astype(int)
    t = t[(t[ncols] > 0).any(axis=1)]
    cols = ["isic_id", "file", "label_10c", "label_2c", "image_type", "patient_id", *ncols, "patient_in_beta_1000"]
    return t[cols].sort_values(["patient_id", "isic_id"]).reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("--split", choices=sorted(OTHERS), default="test")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    df = shared_patients(a.root, a.split)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(a.out, index=False)
    m = pd.read_csv(a.root / "manifest.csv", dtype=str, keep_default_na=False)
    x = m[m.split == a.split]
    parts = ", ".join(f"{(df[f'n_{s}_images_same_patient'] > 0).sum()} with {s}" for s in OTHERS[a.split])
    print(f"{len(df)} of {len(x)} {a.split} images ({(x.patient_id != '').sum()} with a patient_id) share a patient with "
          f"{' or '.join(OTHERS[a.split])}: {parts}, {df.patient_in_beta_1000.sum()} with the beta 1,000; "
          f"{df.patient_id.nunique()} patients -> {a.out}")


if __name__ == "__main__":
    main()
