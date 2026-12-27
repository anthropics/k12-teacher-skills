"""Regression tests for the render-time pipe-table repair in both skills' lesson_common.py.

Absolute value and conditional probability also use '|', so two such lines in a row must not be
read as a markdown table. Standard library only: python -m unittest discover -s tests
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("k12-lesson-plan-creation", "k12-lesson-differentiation")


def load(skill):
    path = ROOT / "plugin" / "skills" / skill / "scripts" / "lesson_common.py"
    spec = importlib.util.spec_from_file_location(f"lesson_common_{skill}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def expand(module, text):
    doc = {"sections": [{"heading": "Practice",
                         "blocks": [{"type": "paragraph", "text": text}]}]}
    return module.expand_document(doc)["sections"][0]["blocks"]


class PipeTableRepairTest(unittest.TestCase):
    MATH = (
        "1. |-8| = ____\n2. |5| = ____",
        "Compare |-3| and |2|.\nThen order |-5| and |4| from least to greatest.",
        "Solve |x| = 4.\nSolve |x - 2| = 6.",
        "|-8| > |5|\n|-2| < |-9|",
        "|-8|\n|5|\n|x| + |y|",
        "Find P(A|B) and P(B|A).\nThen compare P(C|D) with P(D|C).",
    )

    TABLES = (
        "| x | y |\n|---|---|\n| 1 | 2 |",
        "| x | y |\n|:--|--:|\n| 1 | 2 |",
        "| x | y |\n| 1 | 2 |",
        "| x | y | |---|---| | 1 | 2 |",
    )

    def test_math_notation_stays_prose(self):
        for skill in SKILLS:
            module = load(skill)
            for text in self.MATH:
                with self.subTest(skill=skill, text=text):
                    self.assertEqual(expand(module, text),
                                     [{"type": "paragraph", "text": text}])

    def test_tables_are_still_converted(self):
        expected = [{"type": "table", "headers": ["x", "y"], "rows": [["1", "2"]]}]
        for skill in SKILLS:
            module = load(skill)
            for text in self.TABLES:
                with self.subTest(skill=skill, text=text):
                    self.assertEqual(expand(module, text), expected)

    def test_three_column_table_without_outer_pipes_is_still_converted(self):
        expected = [{"type": "table", "headers": ["x", "y", "z"], "rows": [["1", "2", "3"]]}]
        for skill in SKILLS:
            with self.subTest(skill=skill):
                self.assertEqual(expand(load(skill), "x | y | z\n---|---|---\n1 | 2 | 3"), expected)

    def test_math_line_before_a_table_is_not_swallowed(self):
        text = "Find |a| and |b|.\n| x | y |\n| 1 | 2 |"
        for skill in SKILLS:
            with self.subTest(skill=skill):
                self.assertEqual(expand(load(skill), text), [
                    {"type": "paragraph", "text": "Find |a| and |b|."},
                    {"type": "table", "headers": ["x", "y"], "rows": [["1", "2"]]},
                ])


if __name__ == "__main__":
    unittest.main()
