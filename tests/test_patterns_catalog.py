"""Tests Python du catalogue de patterns.

Lancer : python -m unittest discover -s tests -p "test_*.py"
Ils vérifient la source content_src/patterns.py ET le catalogue généré.
"""
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "content_src"))
import patterns  # noqa: E402

CATALOG = os.path.join(ROOT, "docs", "content", "catalog.json")
TASKS = os.path.join(ROOT, "docs", "content", "tasks")

REQUIRED_SECONDARIES = {
    "e12t3": "sql_calendar_series",
    "h19t3": "sql_window_offset",
    "e10t1": "spark_window_dedup_lag",
    "f13t2": "spark_window_dedup_lag",
    "f14t2": "spark_window_dedup_lag",
    "f17t1": "spark_window_dedup_lag",
    "f18t2": "spark_joins_anti",
    "e02t1": "spark_cleaning_try_cast",
    "e16t1": "spark_cleaning_try_cast",
    "e18t1": "spark_cleaning_try_cast",
    "f11t1": "spark_cleaning_try_cast",
}


def load_catalog():
    with open(CATALOG, encoding="utf-8") as fh:
        return json.load(fh)


class PatternCatalogTest(unittest.TestCase):
    def setUp(self):
        self.cat = load_catalog()
        self.ids = list(self.cat["tasks"])

    def test_282_exercises_preserved(self):
        self.assertEqual(len(self.ids), 282)
        self.assertEqual(len(set(self.ids)), 282)

    def test_every_exercise_classified(self):
        self.assertEqual(set(self.ids), set(patterns.TASK_PATTERNS))
        for tid in self.ids:
            entry = patterns.TASK_PATTERNS[tid]
            self.assertIn(entry[0], patterns.PATTERNS, tid)
            for pid in entry[1]:
                self.assertIn(pid, patterns.PATTERNS, tid)
                self.assertNotEqual(pid, entry[0], tid)

    def test_catalog_matches_source(self):
        for tid in self.ids:
            self.assertEqual(self.cat["tasks"][tid]["patterns"]["primary"], patterns.TASK_PATTERNS[tid][0])
            self.assertEqual(self.cat["tasks"][tid]["patterns"]["secondary"], list(patterns.TASK_PATTERNS[tid][1]))

    def test_required_secondary_associations(self):
        for tid, pid in REQUIRED_SECONDARIES.items():
            self.assertIn(pid, patterns.TASK_PATTERNS[tid][1], tid)
            self.assertIn(pid, self.cat["tasks"][tid]["patterns"]["secondary"], tid)

    def test_top_words_uses_hash_map_and_sorting_patterns(self):
        primary, secondary = patterns.TASK_PATTERNS["p1m8"]
        self.assertEqual(primary, "p_hash_map")
        self.assertIn("p_sorting", secondary)
        self.assertEqual(self.cat["tasks"]["p1m8"]["patterns"]["primary"], primary)
        self.assertIn("p_sorting", self.cat["tasks"]["p1m8"]["patterns"]["secondary"])

    def test_fiches_complete(self):
        self.assertEqual(len(self.cat["patterns"]), len(patterns.PATTERNS))
        keys = ("name", "lang", "category", "difficulty", "signals", "principle", "template",
                "explanation", "complexity", "pitfalls", "edge_cases", "alternatives")
        for pid, fiche in self.cat["patterns"].items():
            for key in keys:
                self.assertTrue(fiche.get(key) not in (None, "", []), f"{pid} : {key}")
            self.assertTrue(fiche["complexity"]["time"])
            self.assertTrue(fiche["complexity"]["space"])
            self.assertTrue(fiche["alternatives"])

    def test_validate_returns_no_error(self):
        self.assertEqual(patterns.validate(self.ids), [])

    def test_task_files_keep_solution_and_statement(self):
        for tid in self.ids:
            path = os.path.join(TASKS, tid + ".json")
            self.assertTrue(os.path.exists(path), tid)
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
            self.assertTrue(doc.get("desc"), tid)
            self.assertTrue(doc.get("solution"), tid)
            self.assertTrue(doc.get("visible"), tid)
            self.assertEqual(doc["patterns"], self.cat["tasks"][tid]["patterns"])

    def test_no_pattern_replaces_task_metadata(self):
        for tid in self.ids:
            self.assertTrue(self.cat["tasks"][tid].get("name"), tid)
            self.assertTrue(self.cat["tasks"][tid].get("lang"), tid)
            self.assertIsInstance(self.cat["tasks"][tid].get("tests"), int, tid)


if __name__ == "__main__":
    unittest.main()
