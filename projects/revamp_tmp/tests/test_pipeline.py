"""Edge cases of the v5 pipeline: check_records.py, apply_review.py, build_vectors.py, classes.py.

Run from projects/revamp_tmp:  ../../.venv/bin/python -m pytest tests -q
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import check_records as cr  # noqa: E402
from build_vectors import n_combinations  # noqa: E402
from classes import lookup  # noqa: E402

PAPER = "test_paper"
TEXT = ("Figure 1. A firm, dome-shaped violaceous nodule on the left calf of a 41-year-old woman. "
        "Of the 20 lesions, 14 showed a blue-grey veil and none showed a regular net- work.")


def note(**kw):
    row = {c: "" for c in cr.NOTE_COLS}
    row.update(note_id="N1", record_id="R1", feature_as_written="nodule", occurrence="present", firmness="stated",
               how_seen="clinical_imaging", basis="direct", evidence_type="observational",
               quote="A firm, dome-shaped violaceous nodule")
    row.update(kw)
    return row


def record(**kw):
    row = {c: "" for c in cr.RECORD_COLS}
    row.update(record_id="R1", paper_id=PAPER, record_kind="case", diagnosis_as_written="dermatofibroma",
               **{"class": "DF"}, n_lesions="1", body_site="left calf", patient="41-year-old woman",
               quote="A firm, dome-shaped violaceous nodule on the left calf")
    row.update(kw)
    return row


def write(path, cols, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


@pytest.fixture
def check(tmp_path, monkeypatch):
    (tmp_path / "text").mkdir()
    (tmp_path / "text" / f"{PAPER}.txt").write_text(TEXT, encoding="utf-8")
    monkeypatch.setattr(cr, "HERE", tmp_path)

    def run(records, notes):
        folder = tmp_path / "t"
        write(folder / "records.csv", cr.RECORD_COLS, records)
        write(folder / "notes.csv", cr.NOTE_COLS, notes)
        _, _, problems, warnings = cr.check_paper(folder, PAPER)
        return problems, warnings
    return run


def test_clean_case_passes(check):
    assert check([record()], [note()]) == ([], [])


def test_quote_ignores_whitespace_and_line_break_hyphens(check):
    p, _ = check([record()], [note(quote="none showed a regular network.", feature_as_written="regular network",
                                   occurrence="absent", how_seen="dermoscopy")])
    assert not p


def test_quote_must_otherwise_be_exact(check):
    p, _ = check([record()], [note(quote="A firm dome shaped nodule")])
    assert any("quote not found" in x for x in p)


@pytest.mark.parametrize("value,ok", [("50", True), ("33.3", True), ("0", True), ("100", True),
                                      ("50%", False), ("101", False), ("half", False)])
def test_percent_is_a_bare_number(check, value, ok):
    p, _ = check([record()], [note(), note(note_id="N2", occurrence="optional", percent=value, feature_as_written="veil")])
    assert (not any("percent" in x for x in p)) == ok


def test_count_makes_firmness_stated(check):
    p, _ = check([record()], [note(), note(note_id="N2", occurrence="optional", percent="50", firmness="hedged",
                                           feature_as_written="veil")])
    assert any("makes firmness 'stated'" in x for x in p)


def test_alternative_group_needs_two_optional_notes(check):
    p, _ = check([record()], [note(), note(note_id="N2", occurrence="optional", alternative_group="pattern",
                                           feature_as_written="globular")])
    assert any("only one note" in x for x in p)
    p, _ = check([record()], [note(alternative_group="pattern"),
                              note(note_id="N2", occurrence="optional", alternative_group="pattern", feature_as_written="x")])
    assert any("only optional notes form groups" in x for x in p)


def test_rule_without_logic_is_a_problem(check):
    p, _ = check([record(record_kind="diagnostic_rule", n_lesions="", body_site="", patient="", rule_name="X")], [note()])
    assert any("no combining logic" in x for x in p)


def test_exact_class_mismatch_is_a_problem(check):
    p, _ = check([record(**{"class": "MEL"})], [note()])
    assert any("class_map.csv gives DF" in x for x in p)


def test_warnings(check):
    group = record(record_id="R2", record_kind="study_group", n_lesions="20", body_site="", patient="",
                   diagnosis_as_written="melanoma", **{"class": "MEL"}, quote="Of the 20 lesions",
                   reader_comment="kept as required")
    _, w = check([record(), group], [
        note(), note(note_id="N2", feature_as_written="Nodule"),
        note(note_id="N3", record_id="R2", feature_as_written="regular network", occurrence="absent",
             how_seen="dermoscopy", quote="none showed a regular network"),
        note(note_id="N4", record_id="R2", feature_as_written="veil", evidence_type="consensus",
             how_seen="dermoscopy", occurrence="optional", k="14", n="20", quote="14 showed a blue-grey veil")])
    text = " ".join(w)
    assert "written 2 times" in text and "without k and n" in text
    assert "consensus with no agreement" in text and "old word 'required'" in text


def test_stale_word_inside_a_quotation_is_ignored():
    assert not cr.stale("'none of the criteria required for diagnosis' read as nine features")
    assert cr.stale("marked required as the instruction says")


def comb_note(occurrence, group=""):
    return {"occurrence": occurrence, "alternative_group": group}


def test_n_combinations():
    tp = {"record_kind": "typical_presentation", "rule_min_count": ""}
    assert n_combinations(tp, [comb_note("optional", "g")] * 10) == 10
    assert n_combinations(tp, [comb_note("optional")] * 10) == 1024
    assert n_combinations(tp, [comb_note("optional", "g")] * 2 + [comb_note("optional")] * 2 + [comb_note("present")]) == 8
    rule = {"record_kind": "diagnostic_rule", "rule_min_count": "1"}
    counted = [comb_note("counted")] * 3
    assert n_combinations(rule, counted) == 7
    assert n_combinations(rule, counted + [comb_note("optional")]) == 14


@pytest.mark.parametrize("dx,cls", [("Spitz nevi", "NEVUS"), ("pigmented basal cell carcinomas", "BCC"),
                                    ("Solar lentigo", "OTHER"), ("lentigo maligna", "MEL"),
                                    ("melanoma arising in a dysplastic compound naevus", "MEL"),
                                    ("Bowen's disease", "SCC"), ("Atypical Spitz tumour", "INDET_MEL"),
                                    ("Seborrhoeic keratoses", "OTHER"), ("Scabies", "INFLAM"),
                                    ("something unknown", "OTHER")])
def test_class_lookup(dx, cls):
    assert lookup(dx)[0] == cls


def test_apply_review_additions_escalation_and_no_rubber_stamp(tmp_path):
    root = tmp_path / "repo"
    for f in ("apply_review.py", "check_records.py", "classes.py", "versions.py"):
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        (root / f).write_text((HERE / f).read_text(encoding="utf-8"), encoding="utf-8")
    skill = root / "skill" / "lesion-record-annotation"
    skill.mkdir(parents=True)
    (skill / "class_map.csv").write_text((HERE / "skill/lesion-record-annotation/class_map.csv").read_text(), encoding="utf-8")
    base = root / "annotations" / PAPER / "v5"
    write(base / "process/reader/records.csv", cr.RECORD_COLS, [record()])
    write(base / "process/reader/notes.csv", cr.NOTE_COLS, [note(), note(note_id="N2", feature_as_written="firm")])
    vcols = ["id", "verdict", "passage_found", "fix", "rule", "category", "reason"]
    review = base / "process/review"

    def run():
        return subprocess.run([sys.executable, "apply_review.py", PAPER], cwd=root, capture_output=True, text=True)

    write(review / "verdicts.csv", vcols, [
        {"id": "R1", "verdict": "keep", "passage_found": "yes"},
        {"id": "N1", "verdict": "keep", "passage_found": "yes", "reason": "unsure about this one"},
        {"id": "N2", "verdict": "keep", "passage_found": "yes"}])
    out = run()
    assert out.returncode == 1 and "doubtful" in out.stdout
    write(review / "verdicts.csv", vcols, [
        {"id": "R1", "verdict": "keep", "passage_found": "yes"},
        {"id": "N1", "verdict": "escalate", "passage_found": "yes", "fix": "firmness=hedged",
         "category": "contradiction", "reason": "table and legend disagree"},
        {"id": "N2", "verdict": "fix", "passage_found": "yes", "fix": "how_seen=examination", "reason": "touch"}])
    write(review / "additions.csv", ["table"] + cr.RECORD_COLS + [c for c in cr.NOTE_COLS if c not in cr.RECORD_COLS],
          [dict(note(note_id="N501", feature_as_written="violaceous"), table="notes")])
    out = run()
    assert out.returncode == 0, out.stdout + out.stderr
    notes = list(csv.DictReader(open(base / "notes.csv")))
    assert {n["note_id"]: n["how_seen"] for n in notes}["N2"] == "examination"
    assert {n["note_id"]: n["firmness"] for n in notes}["N1"] == "hedged"
    assert "N501" in {n["note_id"] for n in notes}
    exceptions = (root / "annotations" / "REVIEW_EXCEPTIONS.md").read_text()
    assert re.search(r"\| test_paper \| N1 \| contradiction \|", exceptions)


BETA = ["fried2021_dermoscopy_delphi", "garbe2025_melanoma_guideline", "mahmood2026_perineuriomatous_nevus",
        "menzies1996_featureless_melanoma", "pusiol2015_meltump_case_series"]


@pytest.mark.parametrize("paper", BETA)
def test_skill_quotes_no_beta_paper(paper):
    """No run of 6 words of SKILL.md or REVIEWER.md occurs in a beta paper's running text."""
    path = HERE / "text" / f"{paper}.txt"
    if not path.exists():
        pytest.skip("text/ is not in git; run extract_text.py first")

    def shingles(s, n=6):
        w = re.findall(r"[a-z0-9]+", s.lower())
        return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
    skill = HERE / "skill" / "lesion-record-annotation"
    ours = shingles((skill / "SKILL.md").read_text() + "\n" + (skill / "REVIEWER.md").read_text())
    assert not ours & shingles(path.read_text(encoding="utf-8"))
