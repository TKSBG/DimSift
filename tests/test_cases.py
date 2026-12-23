"""End-to-end checks for the three additional ZWCAD teaching cases."""
import json
from pathlib import Path
import unittest

from PIL import Image
import pypdfium2 as pdf

from dimsift import __version__
from dimsift.cli import outcome
from dimsift.engine import inspect_pdf
from dimsift.report import hits


ROOT = Path(__file__).resolve().parents[1] / "examples"


class MoreCases(unittest.TestCase):
    def check_pair(self, case, texts, notes):
        folder = ROOT / case
        for stem in ("before", "after"):
            with self.subTest(case=case, revision=stem):
                report = inspect_pdf(folder / f"{stem}.pdf")
                stored = json.loads((folder / f"{stem}.json").read_text("utf8"))
                self.assertEqual(report["sha256"], stored["sha256"])
                self.assertEqual(stored["version"], __version__)
                self.assertEqual(outcome(report), int(stem == "before"))
                self.assertEqual(stored["exit_code"], outcome(report))
                page, = report["pages"]
                self.assertEqual(page["paper_mm"], [420, 297])
                self.assertFalse(page["warnings"])
                detected = hits(page)
                lines = [h["text"] for h in detected if h["kind"] == "line"]
                self.assertCountEqual(lines, texts if stem == "before" else [])
                self.assertEqual(len(detected)-len(lines), notes if stem == "before" else 0)
                html = (folder / f"{stem}.html").read_text("utf8")
                data = json.loads(html.split('type="application/json">', 1)[1].split("</script>", 1)[0])
                self.assertEqual(data["sha256"], report["sha256"])
                self.assertEqual(len(data["pages"][0]["hits"]), len(detected))

    def test_spindle(self):
        self.check_pair("spindle", ["40±0.05", "7±0.05", "φ50", "0.02"], 0)

    def test_plate(self):
        self.check_pair("plate", ["35±0.05", "30±0.05", "140±0.05"], 0)

    def test_link(self):
        self.check_pair("link", ["132±0.05", "φ36", "0"], 1)

    def test_assets(self):
        for key in ("flange", "spindle", "plate", "link"):
            folder = ROOT / key
            self.assertTrue((folder / f"{key}.step").read_bytes().startswith(b"ISO-10303-21"))
            self.assertIn("webgl2", (folder / "model.html").read_text("utf8"))
            with pdf.PdfDocument(folder / "workshop.pdf") as doc:
                self.assertEqual(len(doc), 2)
            for index in (1, 2):
                with Image.open(folder / f"card{index}.png") as img:
                    self.assertEqual(img.width, 1600)
                    img.verify()
