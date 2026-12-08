"""Stanford's Diverse Dermatology Images: the manifest the pipeline reads, written from the set's own metadata.

  python -m qaemb.ddi prepare            # reads <root>/**/ddi_metadata.csv and the images under <root>, writes <root>/manifest.csv
  python -m qaemb.ddi prepare <root>     # another folder than data.root of conf/exp/data/D6_ddi.yaml

The set is under a research use agreement: it stays in a folder outside the repository (see D6_ddi.yaml), and this
command is started by Nicole, not by the coding agent. It reads and writes inside <root> only and prints counts only.
manifest.csv has the layout of the 10,000-image set's manifest: isic_id (DDI_<file name without extension>), file
(path below <root>), lesion_id (the same identifier: the set records neither lesion nor patient), patient_id (empty),
split "ddi", label_2c (benign or malignant), skin_tone (12, 34 or 56) and disease (the set's own name).
"""
import sys
from pathlib import Path

import pandas as pd
from omegaconf import OmegaConf

from .config import CONF, ROOT
from .models.ddi import read_metadata


def prepare(root: Path) -> None:
    root = root.resolve()
    if root.is_relative_to(ROOT):
        raise SystemExit(f"{root} lies inside the repository; the set has to stay outside it")
    metas = sorted(root.rglob("ddi_metadata.csv"))
    if len(metas) != 1:
        raise SystemExit(f"Expected one ddi_metadata.csv under {root}, found {len(metas)}")
    df = read_metadata(metas[0])
    files = {}
    for p in root.rglob("*"):
        if p.suffix.lower() in (".png", ".jpg", ".jpeg") and "outputs" not in p.relative_to(root).parts:
            files.setdefault(p.name, p)
    missing = [f for f in df.file if Path(f).name not in files]
    if missing:
        raise SystemExit(f"{len(missing)} of {len(df)} images named in {metas[0].name} were not found under {root}, e.g. {missing[:3]}")
    ids = ["DDI_" + Path(f).stem for f in df.file]
    if len(set(ids)) != len(ids):
        raise SystemExit("Image file names are not unique")
    man = pd.DataFrame({"file": [str(files[Path(f).name].relative_to(root)) for f in df.file], "isic_id": ids, "lesion_id": ids,
                        "patient_id": "", "split": "ddi", "label_2c": df.malignant.map({True: "malignant", False: "benign"}).values,
                        "skin_tone": df.skin_tone.values, "disease": df.disease.values})
    man.to_csv(root / "manifest.csv", index=False)
    print(f"{len(man)} images written to {root / 'manifest.csv'}")
    print(pd.crosstab(man.skin_tone, man.label_2c, margins=True).to_string())
    print(f"{man.disease.nunique()} disease names")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] != "prepare":
        raise SystemExit(__doc__)
    default = OmegaConf.load(CONF / "exp" / "data" / "D6_ddi.yaml").data.root
    prepare(Path(sys.argv[2] if len(sys.argv) > 2 else default))
