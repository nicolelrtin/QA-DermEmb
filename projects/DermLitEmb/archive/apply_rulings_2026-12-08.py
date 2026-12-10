"""Build the version 4 tables from version 3 by applying Nicole's rulings of 2026-12-08.

Run from this folder:  ../../.venv/bin/python apply_rulings_2026-12-08.py
Reads   annotations/<paper>/2026-12-04_reading_skill_v3/records.csv, notes.csv   (left untouched)
Writes  annotations/<paper>/2026-12-08_rulings_skill_v4/records.csv, notes.csv, changes.csv

No paper was re-read. Every change is listed below and written to changes.csv, so the
difference between the two versions is exactly this file.

The rulings (skill/lesion-record-annotation/SKILL.md, version 4):
  A. The occurrence value "required" is renamed "present".
  B. A qualifying word ("often", "common", "can") makes a note hedged, never optional.
     Optional stays only for extra criteria, alternatives, features limited to a
     subtype, site or stage, and partial counts.
  C. "The mentioned dermatoscopic criteria" in Garbe 2025 begins with the passage's
     opening sentence, so "asymmetry of structures" and "multiple colors" belong to it.
  D. A record is named as its sentence names the diagnosis (Menzies: "melanoma").
  E. In a consensus list the final share of the panel decides, not a footnote that
     contradicts it (Fried 2021: three rows at 84% to 100%, threshold 70%).
"""
import csv
from pathlib import Path

HERE = Path(__file__).parent
GARBE, MAHMOOD, MENZIES = ("garbe2025_melanoma_guideline", "mahmood2026_perineuriomatous_nevus",
                           "menzies1996_featureless_melanoma")
FRIED = "fried2021_dermoscopy_delphi"

# Ruling E: (record, note of the same record to copy the fixed columns from, feature, occurrence, agreement, quote)
FRIED_ADDED = [
    ("R1", "N7", "Short fine telangiectasias (superficial BCC)", "optional", "0.88",
     "Short fine telangiectasias                62            88\n   (superficial BCC)a"),
    ("R3", "N13", "Surface scale", "present", "1.00",
     "Surface scalea                            89            100"),
    ("R10", "N38", "Sharp, cut off borders (scalloped/moth-eaten)", "present", "0.84",
     "Sharp, cut off borders                       73            84\n   (scalloped/moth-eaten)a"),
]

# Ruling B: (paper, note) -> new values, with the wording that decides it.
RESET = {
    (GARBE, "N19"): ({"firmness": "hedged"}, 'extra criterion, so optional stays; "common" is a hedge'),
    (GARBE, "N20"): ({"firmness": "hedged"}, 'extra criterion, so optional stays; "common" is a hedge'),
    (GARBE, "N68"): ({"occurrence": "present", "firmness": "hedged"}, '"often eroded or bleeding": description with a qualifier'),
    (GARBE, "N69"): ({"occurrence": "present", "firmness": "hedged"}, '"often eroded or bleeding": description with a qualifier'),
    (GARBE, "N79"): ({"occurrence": "present", "firmness": "hedged"}, '"often with multiple colors and pale areas of regression"'),
    (GARBE, "N80"): ({"occurrence": "present", "firmness": "hedged"}, '"often with multiple colors and pale areas of regression"'),
    (MAHMOOD, "N24"): ({"occurrence": "present", "firmness": "hedged"}, '"can be seen at the edge of a dermatofibroma"'),
    (MENZIES, "N77"): ({"occurrence": "present", "firmness": "hedged"}, '"often have maple leaf-like areas" (review item 1)'),
    (MENZIES, "N78"): ({"occurrence": "present", "firmness": "hedged"}, '"often have ... multiple blue/gray globules" (review item 1)'),
}

# Ruling C: the two opening criteria are copied from the melanoma record (N11, N12)
# into the three Garbe records whose sentences point back to the list.
# (target record, note to copy the linking quote and location from, occurrence, firmness, basis, comment)
GARBE_COPIES = [
    ("R2", "N21", "present", "stated", "explicit_parent",
     "Added 2026-12-08: the opening sentence of the passage belongs to the list that is carried over."),
    ("R3", "N29", "absent", "hedged", "resolved_reference",
     '"lacks most of" the mentioned criteria; added 2026-12-08 on Nicole\'s ruling (review item 2).'),
    ("R4", "N38", "optional", "hedged", "explicit_parent",
     "Added 2026-12-08 for consistency with review item 2; not ruled on by Nicole for this record."),
]


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def write(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


for folder in sorted((HERE / "annotations").iterdir()):
    v3, v4, paper = folder / "2026-12-04_reading_skill_v3", folder / "2026-12-08_rulings_skill_v4", folder.name
    if not (v3 / "notes.csv").exists():
        continue
    rcols, records = read(v3 / "records.csv")
    ncols, notes = read(v3 / "notes.csv")
    by_id = {n["note_id"]: n for n in notes}
    changes = []

    renamed = 0
    for n in notes:                                             # ruling A
        if n["occurrence"] == "required":
            n["occurrence"] = "present"
            renamed += 1
    changes.append(("all", "occurrence", "required", "present", f"renamed in {renamed} notes"))

    for (p, nid), (new, why) in RESET.items():                  # ruling B
        if p == paper:
            for col, val in new.items():
                if by_id[nid][col] != val:
                    changes.append((nid, col, by_id[nid][col], val, why))
                    by_id[nid][col] = val

    next_note = max(int(n["note_id"][1:]) for n in notes) + 1
    if paper == GARBE:                                          # ruling C
        for target, like, occurrence, firmness, basis, comment in GARBE_COPIES:
            for src in ("N11", "N12"):
                new = dict(by_id[like])
                new.update(note_id=f"N{next_note}", record_id=target,
                           feature_as_written=by_id[src]["feature_as_written"],
                           occurrence=occurrence, firmness=firmness, basis=basis,
                           source_quote=by_id[src]["quote"], reader_comment=comment)
                notes.append(new)
                changes.append((new["note_id"], "added", "", f"{target}: {new['feature_as_written']} ({occurrence}, {firmness})", comment))
                next_note += 1

    if paper == FRIED:                                          # ruling E
        for target, like, feature, occurrence, agreement, quote in FRIED_ADDED:
            comment = ("Added 2026-12-08: the table's footnote says the row did not reach consensus, but its final "
                       "share is above the paper's threshold of 70%; Nicole ruled that the share decides.")
            if occurrence == "optional":
                comment += " Optional because the row limits the feature to a subtype."
            new = dict(by_id[like])
            new.update(note_id=f"N{next_note}", record_id=target, feature_as_written=feature,
                       occurrence=occurrence, firmness="stated", agreement=agreement, quote=quote,
                       reader_comment=comment)
            notes.append(new)
            changes.append((new["note_id"], "added", "", f"{target}: {feature} ({occurrence}, share {agreement})", comment))
            next_note += 1

    if paper == MENZIES:                                        # ruling D
        r12 = next(r for r in records if r["record_id"] == "R12")
        new_id = f"R{max(int(r['record_id'][1:]) for r in records) + 1}"
        rec = dict(r12)
        rec.update(record_id=new_id, diagnosis_as_written="melanoma", **{"class": "MEL"},
                   reader_comment="Added 2026-12-08: the melanoma side of the sentence, named as the sentence names it (review item 15).")
        records.append(rec)
        for nid in ("N75", "N76"):
            changes.append((nid, "record_id", by_id[nid]["record_id"], new_id, 'the sentence says "melanoma", not "invasive melanoma"'))
            by_id[nid]["record_id"] = new_id
        next(r for r in records if r["record_id"] == "R11")["reader_comment"] = ""
        changes.append((new_id, "added", "", "typical presentation: melanoma", "holds N75 and N76"))

    v4.mkdir(exist_ok=True)
    write(v4 / "records.csv", rcols, records)
    write(v4 / "notes.csv", ncols, notes)
    with open(v4 / "changes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "column", "was", "now", "reason"])
        w.writerows(changes)
    print(f"{paper}: {len(records)} records, {len(notes)} notes, {len(changes) - 1} changes besides the renaming of {renamed} notes")
