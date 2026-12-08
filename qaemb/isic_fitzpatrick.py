"""ISIC Archive images with a recorded Fitzpatrick skin type: their metadata, a stress-test selection, the images.

  python -m qaemb.isic_fitzpatrick fetch      # metadata of every public image with fitzpatrick_skin_type I to VI
  python -m qaemb.isic_fitzpatrick select     # the stress-test selection of the skin-tone case study
  python -m qaemb.isic_fitzpatrick download   # the selected images and a manifest that S0 can read

fetch     writes data/isic_fitzpatrick/archive_raw.jsonl (one JSON per image, as the archive returns it) and
          archive_fitzpatrick.csv (flattened as in qaemb.isic_metadata). Nothing but the public query is sent.
select    benign lesion images of recorded type IV, V and VI that are not in the laboratory's 10,000-image set (by image,
          lesion and patient), about 100 of each, and as controls benign lesion images of type I and II from the same
          collection; one image per lesion, modality at random, fixed seed (see select()). Writes
          data/isic_fitzpatrick/stress_selection.csv and stress_selection_strata.csv.
thumbs    256-pixel thumbnails of every labelled archive image outside the laboratory set's test split, for validating
          the tone estimate.
download  fetches the selected images (full size) into data/isic_fitzpatrick/images/ and writes manifest.csv and
          isic_metadata.csv in the layout of the 10,000-image set, with split "stress" and label_2c "benign".

The images of the 10,000-image set's test split are used here only as identifiers to exclude; nothing of theirs is read.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .isic_metadata import HEADERS, flatten

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "isic_fitzpatrick"
LAB = ROOT / "data" / "isic_10class_10000"
SEARCH = "https://api.isic-archive.com/api/v2/images/search/"
TYPES = ["I", "II", "III", "IV", "V", "VI"]


def get(url, params=None, tries=5):
    for k in range(tries):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=60)
            if r.status_code == 200:
                return r
        except requests.RequestException:
            pass
        time.sleep(2 ** k)
    raise SystemExit(f"Could not fetch {url}")


def fetch():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    for t in TYPES:
        url, params, n = SEARCH, {"query": f"fitzpatrick_skin_type:{t}", "limit": 100}, None
        while url:
            j = get(url, params).json()
            n = j["count"]
            for r in j["results"]:
                rows[r["isic_id"]] = r
            url, params = j.get("next"), None
        got = sum(1 for r in rows.values() if r["metadata"]["clinical"].get("fitzpatrick_skin_type") == t)
        print(f"  type {t}: {got} of {n} images")
    with open(OUT / "archive_raw.jsonl", "w") as f:
        for i in sorted(rows):
            f.write(json.dumps(rows[i]) + "\n")
    df = pd.DataFrame([flatten(rows[i]) | {"url": rows[i]["files"]["full"]["url"], "bytes": rows[i]["files"]["full"]["size"]} for i in sorted(rows)])
    df.to_csv(OUT / "archive_fitzpatrick.csv", index=False)
    print(f"  {len(df)} images written to {OUT / 'archive_fitzpatrick.csv'}")


def select(per_type: int = 100, seed: int = 0):
    """The archive's darker-skin benign images are almost all one Memorial Sloan Kettering collection built by skin type:
    about 100 lesions per Fitzpatrick type from about ten patients each, every lesion photographed as a clinical
    close-up and with three dermoscopy modes, and beside them as many images of normal skin (diagnosis_2 "Benign -
    Other"; seen on inspection to show no lesion). We take the lesion images only (no finer diagnosis recorded), one
    image per lesion with its modality drawn at random, for types IV, V and VI, and the same for types I and II as
    controls (half of per_type each), so that cases and controls share the institution, the protocol and the mix of
    image types. Images, lesions and patients of the laboratory's 10,000-image set are excluded."""
    a = pd.read_csv(OUT / "archive_fitzpatrick.csv", dtype=str, keep_default_na=False)
    lab = pd.read_csv(LAB / "manifest.csv", dtype=str, keep_default_na=False)
    labmd = pd.read_csv(LAB / "isic_metadata.csv", dtype=str, keep_default_na=False)
    used_les = set(labmd.lesion_id) - {""}
    used_pat = (set(labmd.patient_id) | set(lab.patient_id)) - {""}
    a["in_lab_set"] = a.isic_id.isin(set(lab.isic_id)) | a.lesion_id.isin(used_les) | a.patient_id.isin(used_pat)
    msk = a[a.attribution.str.startswith("Memorial Sloan Kettering") & (a.diagnosis_1 == "Benign")]
    pool = msk[(msk.diagnosis_2 == "") & (msk.lesion_id != "") & ~msk.in_lab_set].copy()
    rng = np.random.default_rng(seed)
    pool["u"] = rng.random(len(pool))
    one = pool.sort_values("u").drop_duplicates("lesion_id")          # one image per lesion, modality at random
    picks, notes = [], []
    for t, group, n in [("IV", "type IV", per_type), ("V", "type V", per_type), ("VI", "type VI", per_type),
                        ("I", "type I or II (controls)", per_type // 2), ("II", "type I or II (controls)", per_type // 2)]:
        cand = one[one.fitzpatrick_skin_type == t]
        got = cand.sort_values("u").head(n)
        picks.append(got.assign(group=group))
        allt = msk[msk.fitzpatrick_skin_type == t]
        notes.append({"recorded_type": t, "group": group, "benign_images_of_the_collection": len(allt),
                      "of_which_normal_skin": int((allt.diagnosis_2 == "Benign - Other").sum()),
                      "of_which_lesion_images_without_finer_diagnosis": int((allt.diagnosis_2 == "").sum()),
                      "set_aside_as_in_the_laboratory_set": int(((allt.diagnosis_2 == "") & allt.in_lab_set).sum()),
                      "lesions_available": len(cand), "patients_available": cand.patient_id.nunique(),
                      "selected": len(got), "patients_selected": got.patient_id.nunique()})
    sel = pd.concat(picks).drop(columns=["u"])
    sel.to_csv(OUT / "stress_selection.csv", index=False)
    pd.DataFrame(notes).to_csv(OUT / "stress_selection_strata.csv", index=False)
    print(pd.DataFrame(notes).to_string())
    print(pd.crosstab(sel.group, sel.image_type + " " + sel.dermoscopic_type))
    print(f"  {len(sel)} images selected")


def thumbs(workers: int = 16):
    """256-pixel thumbnails of every archive image with a recorded type that is not in the laboratory set's test split,
    for validating the tone estimate (data/isic_fitzpatrick/thumbs/)."""
    a = pd.read_csv(OUT / "archive_fitzpatrick.csv", dtype=str, keep_default_na=False)
    lab = pd.read_csv(LAB / "manifest.csv", dtype=str, keep_default_na=False)
    a = a[~a.isic_id.isin(set(lab.isic_id[lab.split == "test"]))]
    (OUT / "thumbs").mkdir(exist_ok=True)

    def one(r):
        p = OUT / "thumbs" / f"{r.isic_id}.jpg"
        if not p.exists() or p.stat().st_size == 0:
            p.write_bytes(get(r.url.replace("/images/", "/thumbnails/").replace(".jpg", "_thumbnail.jpg")).content)
        return 1

    with ThreadPoolExecutor(workers) as ex:
        n = sum(ex.map(one, a.itertuples()))
    print(f"  {n} thumbnails in {OUT / 'thumbs'}")


def download(workers: int = 8):
    sel = pd.read_csv(OUT / "stress_selection.csv", dtype=str, keep_default_na=False)
    (OUT / "images").mkdir(exist_ok=True)

    def one(r):
        p = OUT / "images" / f"{r.isic_id}.jpg"
        if not p.exists() or p.stat().st_size == 0:
            p.write_bytes(get(r.url).content)
        return p.stat().st_size

    with ThreadPoolExecutor(workers) as ex:
        sizes = list(ex.map(one, sel.itertuples()))
    man = pd.DataFrame({"file": "images/" + sel.isic_id + ".jpg", "isic_id": sel.isic_id,
                        "lesion_id": np.where(sel.lesion_id != "", sel.lesion_id, "_s_" + sel.isic_id), "split": "stress",
                        "label_10c": "", "label_4c": "benign", "label_3c": "benign", "label_2c": "benign", "patient_id": sel.patient_id,
                        "image_type": sel.image_type, "license": sel.copyright_license, "attribution": sel.attribution, "in_set_1000": "0",
                        "fitzpatrick_skin_type": sel.fitzpatrick_skin_type, "stress_group": sel.group})
    man.to_csv(OUT / "manifest.csv", index=False)
    sel.drop(columns=["url", "bytes", "in_lab_set", "group"]).to_csv(OUT / "isic_metadata.csv", index=False)
    print(f"  {len(man)} images on disk ({sum(sizes) / 1e6:.0f} MB); manifest at {OUT / 'manifest.csv'}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    {"fetch": fetch, "select": select, "download": download, "thumbs": thumbs}.get(cmd, lambda: sys.exit(__doc__))()
