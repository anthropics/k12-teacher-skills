# SPDX-License-Identifier: Apache-2.0
"""Run with python -m unittest discover -s tests (requires python-docx)."""
from io import BytesIO
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

from docx import Document
from docx.enum.text import WD_TAB_ALIGNMENT


class NumberLineTests(unittest.TestCase):
    def test_mark_positions(self):
        skills = Path(__file__).resolve().parents[1] / "plugin" / "skills"
        for skill in ("k12-lesson-plan-creation", "k12-lesson-differentiation"):
            with patch.object(sys, "path", sys.path.copy()), patch.dict(sys.modules):
                sys.modules.pop("lesson_common", None)
                renderer = runpy.run_path(str(skills / skill / "scripts" / "render_lesson_docx.py"))
            doc = Document()
            theme = renderer["Theme"](None)
            renderer["setup_styles"](doc, theme)
            cases = [(2, [0.5]), (10, [0.6]), (3, [0.5]), (0, [0.6]), (1, []),
                     (4, [0.75, {"position": 0.25, "label": "A"}])]
            for ticks, marks in cases:
                block = dict(min=0, max=1, ticks=ticks, marks=marks)
                renderer["_emit_number_line"](doc, block, theme)

            saved = BytesIO()
            doc.save(saved)
            tables = Document(saved).tables
            self.assertEqual(len(tables), len(cases))
            for table, (ticks, marks) in zip(tables, cases):
                with self.subTest(skill=skill, ticks=ticks):
                    rows = table.rows
                    self.assertEqual(len(rows), 3 if marks else 2)
                    self.assertEqual(rows[-1].cells[0].text, "0")
                    self.assertEqual(rows[-1].cells[-1].text, "1")
                    if not marks:
                        continue
                    cell = rows[0].cells[0]
                    arrows = cell.paragraphs[-1]
                    self.assertEqual(arrows.text.count("▼"), len(marks))
                    stops = list(arrows.paragraph_format.tab_stops)
                    self.assertEqual(len(stops), len(marks))
                    width = sum(column.width for column in table.columns)
                    expected = [0.25, 0.75] if ticks == 4 else marks
                    for stop, fraction in zip(stops, expected):
                        self.assertEqual(stop.alignment, WD_TAB_ALIGNMENT.CENTER)
                        self.assertAlmostEqual(stop.position / width, fraction, places=3)
                    if ticks == 4:
                        self.assertIn("A", cell.paragraphs[0].text)
