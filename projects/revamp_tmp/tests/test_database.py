"""Automated stdlib tests for DermLitEmb database, synonyms, extractor, vectors, and Qwen benchmark.

Run from repo root:
    python3 -m unittest tests/test_database.py -v
"""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import build_database as bd  # noqa: E402
from build_vectors import n_combinations  # noqa: E402


class FakeRect:
    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.width = x1 - x0
        self.height = y1 - y0


class FakePage:
    def __init__(self, width, words):
        self.rect = FakeRect(0, 0, width, 792)
        self._words = words

    def get_text(self, mode, clip=None, flags=0):
        assert mode == "words"
        return self._words


class DatabaseAndPipelineTests(unittest.TestCase):
    def test_stray_v4_paths_removed(self):
        self.assertFalse((HERE / "annotations" / "pusiol2016_meltump_case_series").exists())
        self.assertFalse((HERE / "annotations" / "fried2021_dermoscopy_delphi" / "feedback.md").exists())
        self.assertFalse((HERE / "annotations" / "menzies1996_featureless_melanoma" / "v3").exists())

    def test_synonyms_100_percent_bijective_coverage(self):
        ontology, raw_to_cid = bd.load_ontology(HERE / "database" / "feature_synonyms.json")
        actual_raw = set()
        for p in sorted((HERE / "annotations").iterdir()):
            nf = p / "v5" / "notes.csv"
            if nf.exists():
                with open(nf, encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        actual_raw.add(row["feature_as_written"].strip())
        self.assertEqual(set(raw_to_cid), actual_raw)
        self.assertEqual(len(actual_raw), 351)

    def test_database_outputs_and_semantics(self):
        db = HERE / "database"
        with open(db / "canonical_records.csv", encoding="utf-8") as f:
            recs = list(csv.DictReader(f))
        with open(db / "canonical_notes.csv", encoding="utf-8") as f:
            notes = list(csv.DictReader(f))
        with open(db / "vectors_study_groups.csv", encoding="utf-8") as f:
            sg = list(csv.DictReader(f))
        with open(db / "vectors_cases.csv", encoding="utf-8") as f:
            cases = list(csv.DictReader(f))
        with open(db / "vectors_priors.csv", encoding="utf-8") as f:
            priors = list(csv.DictReader(f))

        self.assertEqual(len(recs), 93)
        self.assertEqual(len(notes), 712)
        self.assertTrue(len(sg) > 0 and len(cases) > 0 and len(priors) > 0)

        # depth_location excluded from all vector tables
        for tbl in (sg, cases, priors):
            self.assertFalse(any("depth_location" in r["how_seen"] for r in tbl))

        # study group probs valid
        for r in sg:
            p = float(r["prob"])
            self.assertGreaterEqual(p, 0.0)
            self.assertLessEqual(p, 1.0)

        # Lallas R1 exhaustive global_pattern vs non-exhaustive regression groups
        lallas_r1 = [r for r in sg if r["global_record_id"] == "lallas2018_melanoma_in_situ_criteria::R1"]
        gp = [r for r in lallas_r1 if r["alternative_group"] == "global_pattern"]
        rt = [r for r in lallas_r1 if r["alternative_group"] == "regression_type"]
        rq = [r for r in lallas_r1 if r["alternative_group"] == "regression_quantity"]
        self.assertTrue(gp and all(r["group_exhaustive"] == "true" and float(r["residual_none_prob"]) == 0.0 for r in gp))
        self.assertTrue(rt and all(r["group_exhaustive"] == "false" and float(r["residual_none_prob"]) > 0.0 for r in rt))
        self.assertTrue(rq and all(r["group_exhaustive"] == "false" and float(r["residual_none_prob"]) > 0.0 for r in rq))

        # Aligned wide columns across all 3 wide matrices
        meta_sets = {
            "matrix_study_groups_wide.csv": {"global_record_id", "paper_id", "diagnosis_as_written", "class", "n_lesions"},
            "matrix_cases_wide.csv": {"global_record_id", "paper_id", "diagnosis_as_written", "class", "body_site", "patient"},
            "matrix_priors_wide.csv": {"global_record_id", "paper_id", "record_kind", "diagnosis_as_written", "class", "rule_name", "rule_min_count"},
        }
        feat_lists = []
        for fname, mcols in meta_sets.items():
            with open(db / fname, encoding="utf-8") as f:
                cols = csv.DictReader(f).fieldnames
            feat_lists.append([c for c in cols if c not in mcols])
        self.assertEqual(feat_lists[0], feat_lists[1])
        self.assertEqual(feat_lists[1], feat_lists[2])

    def test_n_combinations_exhaustive_vs_at_most_one(self):
        rec = {"record_kind": "study_group", "rule_min_count": ""}
        exh = [
            {"occurrence": "optional", "alternative_group": "g", "k": "60", "n": "100"},
            {"occurrence": "optional", "alternative_group": "g", "k": "40", "n": "100"},
        ]
        cond = [
            {"occurrence": "optional", "alternative_group": "g", "k": "50", "n": "100"},
            {"occurrence": "optional", "alternative_group": "g", "k": "30", "n": "100"},
        ]
        self.assertEqual(n_combinations(rec, exh), 2)
        self.assertEqual(n_combinations(rec, cond), 3)

    def test_extract_layout_parts_logic(self):
        # Simulate layout_parts directly without requiring pymupdf in stdlib python3
        # Full-width multi-column table with narrow spacing (<14pt gap around mid=300) stays whole
        full_width_words = [
            (40, 100, 140, 112, "Criterion"),
            (160, 100, 294, 112, "MIS (n=325)"),
            (305, 100, 420, 112, "Nevi (n=312)"),
            (440, 100, 560, 112, "SK (n=67)"),
        ]
        side_by_side_words = [
            (40, 100, 150, 112, "LeftFeat"),
            (200, 100, 250, 112, "85%"),
            (330, 100, 440, 112, "RightFeat"),
            (500, 100, 550, 112, "92%"),
        ]
        import extract_text as et
        full_res = et.layout_parts(FakePage(600, full_width_words), FakeRect(30, 90, 570, 300))
        side_res = et.layout_parts(FakePage(600, side_by_side_words), FakeRect(30, 90, 570, 300))
        self.assertEqual(len(full_res), 1)
        self.assertEqual(len(side_res), 2)

    def test_benchmark_self_check_perfect(self):
        p = subprocess.run(
            [sys.executable, str(HERE / "qwen_harness" / "benchmark_qwen.py"), "--gold", "v5", "--candidate", "v5"],
            cwd=str(HERE), capture_output=True, text=True, check=True,
        )
        line = [ln for ln in p.stdout.splitlines() if ln.startswith("MACRO_JSON:")][0]
        macro = json.loads(line.split("MACRO_JSON:", 1)[1].strip())
        for k, v in macro.items():
            self.assertEqual(v, 1.0, f"Expected 1.0 for {k}, got {v}")


if __name__ == "__main__":
    unittest.main()
