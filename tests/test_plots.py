"""Test the actual ZWCAD plots as well as the synthetic engine fixtures."""
import json
from pathlib import Path
import unittest

from dimsift.cli import outcome
from dimsift.engine import inspect_pdf
from dimsift.report import hits

BASE = Path(__file__).resolve().parents[1] / "examples" / "flange"


class PlotTests(unittest.TestCase):
    def test_reference_sheets(self):
        for stem, code, counts in (("before", 1, (3, 1)), ("after", 0, (0, 0))):
            with self.subTest(sheet=stem):
                result = inspect_pdf(BASE / (stem + ".pdf"))
                reference = json.loads((BASE / (stem + ".json")).read_text("utf-8"))
                self.assertEqual(result["sha256"], reference["sha256"])
                self.assertEqual(outcome(result), code)
                self.assertEqual(len(result["pages"]), 1)
                page = result["pages"][0]
                self.assertEqual(page["warnings"], [])
                self.assertEqual(page["paper_mm"], [420, 297])
                stats = page["stats"]
                self.assertEqual((stats["line_ink_hits"], stats["text_ink_hits"]), counts)
                markers = hits(page)
                self.assertEqual(len(markers), sum(counts))
                if stem == "before":
                    self.assertEqual({row["text"] for row in markers if row["kind"] == "line"},
                                     {"22±0.05", "φ146±0.05", "φ52H7"})
                    self.assertEqual(markers[0]["kind"], "text")
                    self.assertIn("通孔", markers[0]["text"] + markers[0]["other"])
