"""One-off, 2026-12-09: build each paper's v5 reader tables from its v4 tables.

Was run from the project folder (before it moved to archive/):  ../../.venv/bin/python build_v5_reader.py

Reads   annotations/<paper>/v4/records.csv, notes.csv (and, for Pusiol, v4/process/reader/ to
        restore rows the v4 reviewer deleted)
Writes  annotations/<paper>/v5/process/reader/records.csv, notes.csv
        annotations/<paper>/v5/process/changes.csv   one row per change, with its source

What it does, for every paper: adds the column alternative_group; sets class from
class_map.csv; removes comments that only guessed at the class. Then it applies the row-level
corrections locked in handoff/V4_AUDIT_AND_FIXES.md, section 1 (with Nicole's decisions of
section 3). The adversarial review of REVIEWER.md version 5 runs on these tables afterwards.
"""
import csv
import re
from pathlib import Path

from check_records import NOTE_COLS, RECORD_COLS
from classes import lookup

HERE = Path(__file__).parent
AUDIT = "V4_AUDIT_AND_FIXES.md"


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write(path, cols, table):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(table)


class Paper:
    def __init__(self, paper, v4_folder=None, new_id=None):
        self.paper = new_id or paper
        src = HERE / "annotations" / (v4_folder or self.paper) / "v4"
        self.src = src
        self.records = read(src / "records.csv")
        self.notes = read(src / "notes.csv")
        for n in self.notes:
            n.setdefault("alternative_group", "")
        self.log = []

    def rec(self, rid):
        return next(r for r in self.records if r["record_id"] == rid)

    def note(self, nid):
        return next(n for n in self.notes if n["note_id"] == nid)

    def set(self, row, col, val, why):
        key = row.get("note_id") or row["record_id"]
        if row.get(col, "") != val:
            self.log.append({"id": key, "change": "set", "column": col, "old": row.get(col, ""),
                             "new": val, "why": why})
            row[col] = val

    def delete(self, rid=None, nid=None, why=""):
        if rid:
            self.records = [r for r in self.records if r["record_id"] != rid]
            self.log.append({"id": rid, "change": "delete record", "column": "", "old": "", "new": "", "why": why})
        if nid:
            self.notes = [n for n in self.notes if n["note_id"] != nid]
            self.log.append({"id": nid, "change": "delete note", "column": "", "old": "", "new": "", "why": why})

    def add_note(self, row, why):
        full = {c: "" for c in NOTE_COLS}
        full.update(row)
        self.notes.append(full)
        self.log.append({"id": full["note_id"], "change": "add note", "column": "", "old": "",
                         "new": full["feature_as_written"], "why": why})

    def add_record(self, row, why):
        full = {c: "" for c in RECORD_COLS}
        full.update(row)
        self.records.append(full)
        self.log.append({"id": full["record_id"], "change": "add record", "column": "", "old": "",
                         "new": full["diagnosis_as_written"], "why": why})

    def common(self):
        for r in self.records:
            self.set(r, "paper_id", self.paper, "paper id")
            cls, how = lookup(r["diagnosis_as_written"])
            self.set(r, "class", cls, f"class_map.csv ({how})")
            if re.search(r"Class uncertain", r["reader_comment"]):
                self.set(r, "reader_comment", re.sub(r"\s*Class uncertain between [A-Z_]+ and [A-Z_]+\.", "",
                                                     r["reader_comment"]).strip(), "class now from class_map.csv")

    def save(self):
        out = HERE / "annotations" / self.paper / "v5" / "process"
        self.records.sort(key=lambda r: int(r["record_id"][1:]))
        self.notes.sort(key=lambda n: (int(n["record_id"][1:]), int(n["note_id"][1:])))
        write(out / "reader" / "records.csv", RECORD_COLS, self.records)
        write(out / "reader" / "notes.csv", NOTE_COLS, self.notes)
        write(out / "changes.csv", ["id", "change", "column", "old", "new", "why"], self.log)
        print(f"{self.paper}: {len(self.records)} records, {len(self.notes)} notes, {len(self.log)} changes")


def pusiol():
    p = Paper("pusiol2016_meltump_case_series", "pusiol2015_meltump_case_series", "pusiol2015_meltump_case_series")
    p.common()
    reader = {n["note_id"]: n for n in read(p.src / "process" / "reader" / "notes.csv")}
    reader_r = {r["record_id"]: r for r in read(p.src / "process" / "reader" / "records.csv")}
    why = f"{AUDIT} 1.A"
    # Case records: Table 1 is now extracted intact.
    case_no = {}
    for r in p.records:
        m = re.search(r"\[case (\d+)\]", r["location"])
        if r["record_kind"] == "case" and m:
            case_no[r["record_id"]] = m.group(1)
            p.set(r, "reader_comment", f"Age, sex and site from Table 1, case {m.group(1)}.", "Table 1 now intact")
    p.set(p.rec("R4"), "body_site", "Trunk", why + " (Table 1, case 3)")
    p.set(p.rec("R5"), "body_site", "Back", why + " (Table 1, case 4)")
    sizes = [("R5", "N87", "sized 6x5 mm", "Asymmetric pigmented lesion with a flat light brown component and a raised "
              "blue-grayish area with smooth surface, blurred margins and sized 6x5 mm.", 4),
             ("R7", "N90", "sized 9x6 mm", "Slightly raised pigmented lesion with color variegation and sharp borders, "
              "sized 9x6 mm.", 12),
             ("R8", "N91", "sized 6x4 mm", "Asymmetric hypochromic flat lesion with irregular borders sized 6x4 mm.", 13),
             ("R9", "N92", "sized 6x4 mm", "Pigmented slightly raised oval lesion, with color variegation, blurred "
              "irregular borders, sized 6x4 mm.", 14)]
    for rid, nid, feat, quote, case in sizes:
        p.add_note({"note_id": nid, "record_id": rid, "feature_as_written": feat, "occurrence": "present",
                    "firmness": "stated", "how_seen": "naked_eye", "basis": "direct", "evidence_type": "observational",
                    "quote": quote, "location": f"Table 1, case {case}, CLINICAL FEATURES",
                    "reader_comment": ""}, why + " (size dropped by the old extraction)")
    cell7 = ("A lesion devoid of evident pigmentation, vascular pattern with irregular vessels (glomerular, linear and "
             "hairpin) throughout the lesion.")
    p.add_note({"note_id": "N88", "record_id": "R6", "feature_as_written": "evident pigmentation", "occurrence": "absent",
                "firmness": "stated", "how_seen": "dermoscopy", "basis": "direct", "evidence_type": "observational",
                "quote": cell7, "location": "Table 1, case 7, DERMOSCOPY"}, why + " (case 7 dermoscopy restored)")
    p.add_note({"note_id": "N89", "record_id": "R6",
                "feature_as_written": "vascular pattern with irregular vessels (glomerular, linear and hairpin) throughout the lesion",
                "occurrence": "present", "firmness": "stated", "how_seen": "dermoscopy", "basis": "direct",
                "evidence_type": "observational", "quote": cell7, "location": "Table 1, case 7, DERMOSCOPY"},
               why + " (case 7 dermoscopy restored)")
    n49 = dict(reader["N49"])
    n49["alternative_group"] = ""
    n49["reader_comment"] = ("Table 1 (case 13) prints 'hypochromic' for this lesion; the legend's 'hypercromic' is kept "
                             "(Nicole, 2026-12-09: it matches the photograph and the 'Compound pigmented' histology). "
                             "'hypercromic' is the paper's spelling.")
    p.add_note(n49, f"{AUDIT} 3, decision 2")
    for r in p.records:
        if "scrambled" in r["reader_comment"]:
            p.set(r, "reader_comment", "", "Table 1 now intact")
    for n in p.notes:
        if "scrambled" in n["reader_comment"]:
            p.set(n, "reader_comment", "From the CLINICAL FEATURES cell of Table 1.", "Table 1 now intact")
        if n["how_seen"] == "naked_eye" and "Figure" in n["location"] and "Table" not in n["location"]:
            p.set(n, "how_seen", "clinical_imaging", f"{AUDIT} 1.A (figure legend describing a photograph)")
    # R11, the AFIP definition, restored as a typical presentation.
    r11 = dict(reader_r["R11"])
    r11["paper_id"] = p.paper
    r11["reader_comment"] = ("Descriptive definition the paper quotes from the AFIP fascicle (Elder and Murphy); "
                             "restored by Nicole's decision of 2026-12-09.")
    p.add_record(r11, f"{AUDIT} 3, decision 1")
    for nid in ("N71", "N72", "N73"):
        n = dict(reader[nid])
        n["alternative_group"] = ""
        n["reader_comment"] = {"N71": "'often'.", "N72": "'frequently'.", "N73": ""}[nid]
        p.add_note(n, f"{AUDIT} 3, decision 1")
    # R13, the 7-point checklist with no scores or threshold, becomes part of the melanoma presentation R12.
    for nid in ("N80", "N81", "N82", "N83", "N84", "N85", "N86"):
        n = p.note(nid)
        p.set(n, "record_id", "R12", f"{AUDIT} 3, decision 4")
        p.set(n, "occurrence", "optional", f"{AUDIT} 3, decision 4")
        p.set(n, "firmness", "stated", f"{AUDIT} 3, decision 4")
        p.set(n, "evidence_type", "observational", "default: consensus only for voted items")
        p.set(n, "reader_comment", "From cited Argenziano 7-point checklist; scoring/threshold not stated in paper.",
              f"{AUDIT} 3, decision 4")
    p.delete(nid="N82", why="duplicate of N78 (atypical vascular pattern, already present in R12)")
    p.set(p.note("N78"), "reader_comment", "Also an item of the cited 7-point checklist.", "merged duplicate N82")
    p.delete(rid="R13", why=f"{AUDIT} 3, decision 4: checklist without combining logic, now in R12")
    p.set(p.note("N77"), "reader_comment", "", "default: a histological correlate of a clinic-visible feature is mechanistic")
    p.save()


def garbe():
    p = Paper("garbe2025_melanoma_guideline")
    p.common()
    why = f"{AUDIT} 1.B"
    for n in p.notes:
        if n["evidence_type"] == "consensus":
            p.set(n, "evidence_type", "observational", why + " (unvoted guideline text)")
    for nid in ("N1", "N2"):
        p.set(p.note(nid), "alternative_group", "pigmentation", why)
    p.set(p.note("N2"), "reader_comment",
          "Also stated in section 7.1: 'Less frequently, melanoma might be hypo- or amelanotic' (N11, merged here).",
          why + " (deduplicate N11)")
    p.set(p.note("N1"), "reader_comment", "", "how_seen default: unstated appearance is naked_eye")
    p.delete(nid="N11", why=why + ": duplicates N2 (amelanotic) in the same record")
    # Merge R3 (Amelanotic melanoma) into R4 (Amelanotic/hypomelanotic melanoma).
    for n in p.notes:
        if n["record_id"] == "R3":
            p.set(n, "record_id", "R4", f"{AUDIT} 3, decision 3")
    r4 = p.rec("R4")
    p.set(r4, "reader_comment", "Merged with the record 'Amelanotic melanoma' (section 7.3), the same entity.",
          f"{AUDIT} 3, decision 3")
    p.delete(rid="R3", why=f"{AUDIT} 3, decision 3: merged into R4")
    p.set(p.note("N41"), "reader_comment", "The definition names macroscopic and dermoscopic evaluation; recorded once, "
          "as dermoscopy (default: the most specific modality).", f"{AUDIT} 3, decision 3")
    p.delete(nid="N40", why=f"{AUDIT} 3, decision 3: duplicate of N41")
    for nid in ("N3", "N4", "N5", "N6", "N80"):
        p.set(p.note(nid), "firmness", "hedged", why + " ('Typical', 'primarily' are on the hedge list)")
        p.set(p.note(nid), "reader_comment", "", "superseded by the default hedge list")
    p.set(p.note("N102"), "feature_as_written", "atypical pigment network", f"{AUDIT} 3, decision 5")
    p.set(p.note("N102"), "reader_comment", "'atypical' distributed over 'atypical globules and pigment network'.",
          f"{AUDIT} 3, decision 5")
    p.set(p.note("N118"), "reader_comment",
          "Publisher typo for 'parallel ridge pattern', printed so in the PDF (p. 8); copied as printed.", why)
    # The EFG rule: no combining logic stated, so its items join the nodular melanoma presentation R10.
    for nid in ("N86", "N87", "N88"):
        n = p.note(nid)
        p.set(n, "record_id", "R10", f"{AUDIT} 3, decision 4")
        p.set(n, "occurrence", "optional", f"{AUDIT} 3, decision 4")
        p.set(n, "firmness", "stated", f"{AUDIT} 3, decision 4")
        p.set(n, "reader_comment", "From cited EFG rule; combining logic not stated in paper.", f"{AUDIT} 3, decision 4")
    p.delete(rid="R11", why=f"{AUDIT} 3, decision 4: rule without combining logic, items now in R10")
    p.save()


def menzies():
    p = Paper("menzies1996_featureless_melanoma")
    p.common()
    why = f"{AUDIT} 1.C"
    n85 = p.note("N85")
    p.set(n85, "percent", "50", why + " (bare number)")
    p.set(n85, "firmness", "stated", why + " (default: counts win)")
    p.set(n85, "reader_comment", "A percentage of lesions: optional, and stated although the sentence says 'can be seen'.",
          "default: counts win")
    for n in p.notes:
        if n["record_id"] == "R1" and n["evidence_type"] == "consensus":
            p.set(n, "evidence_type", "observational", why + " (the authors' own data-derived model)")
    p.set(p.note("N1"), "reader_comment", "", "evidence_type settled by the default policy")
    n16 = p.note("N16")
    p.set(n16, "k", "0", why)
    p.set(n16, "n", "6", why)
    p.save()


def fried():
    p = Paper("fried2021_dermoscopy_delphi")
    p.common()
    why = f"{AUDIT} 1.D"
    for n in p.notes:
        if n["record_id"] in ("R16", "R26"):
            p.set(n, "alternative_group", "global_pattern", why)
    for nid in ("N67", "N68"):
        p.set(p.note(nid), "occurrence", "optional", why)
        p.set(p.note(nid), "alternative_group", "global_pattern", why)
    p.set(p.rec("R20"), "reader_comment", "Vascular pattern and starburst pattern are alternative global patterns "
          "(alternative_group global_pattern); negative network and white shiny lines are independent features.", why)
    p.set(p.note("N18"), "reader_comment", "'usually' qualifies where the vessels lie, not whether they are present: "
          "present, stated (default: a qualifier inside the feature phrase).", why + " (stale wording)")
    p.set(p.rec("R10"), "reader_comment", "'planuswlike' is a publisher typo printed in the JAMA table (checked in the "
          "PDF); copied as printed.", why)
    p.set(p.rec("R25"), "quote", "Amelanotic/hypomelanotic melanomab 88",
          "new extraction: footnote mark 'b' sits on the row label")
    p.save()


def mahmood():
    p = Paper("mahmood2026_perineuriomatous_nevus")
    p.common()
    r2 = p.rec("R2")
    site = r2["body_site"]
    p.set(r2, "body_site", "", f"{AUDIT} 1.E (site names only)")
    p.set(r2, "reader_comment", f"{r2['reader_comment']} Table 1 gives the site as: '{site}'.".strip(),
          f"{AUDIT} 1.E")
    p.save()


if __name__ == "__main__":
    pusiol()
    garbe()
    menzies()
    fried()
    mahmood()
