"""Synthetic, disposable PDF drawings for engine regression tests."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from dimsift import engine
from dimsift.engine import inspect_pdf


class DrawingTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "drawing.pdf"
        self.canvas = Canvas(str(self.path), pagesize=(240, 180), invariant=1)

    def pages(self, **kwargs):
        self.canvas.save()
        return inspect_pdf(self.path, **kwargs)["pages"]

    def test_clear_drawing(self):
        self.canvas.drawString(40, 100, "123")
        self.canvas.line(35, 94, 70, 94)
        page, = self.pages()
        self.assertEqual(page["warnings"], [])
        self.assertEqual(page["stats"]["chars"], 3)
        self.assertEqual(page["stats"]["segments"], 1)
        for key in ("line_ink_hits", "cross_text_pairs", "near_glyph", "in_text_gap"):
            self.assertEqual(page[key], [])
        self.assertNotIn("text", page)
        self.assertNotIn("vectors", page)

    def test_line_and_text_intersections_leave_file_unchanged(self):
        self.canvas.drawString(40, 100, "123")
        self.canvas.line(35, 104, 70, 104)
        self.canvas.showPage()
        self.canvas.drawString(40, 100, "123")
        self.canvas.drawString(41, 101, "456")
        self.canvas.save()
        before = self.path.read_bytes()
        report = inspect_pdf(self.path, full=True)
        self.assertEqual(report["sha256"], hashlib.sha256(before).hexdigest())
        self.assertEqual(report["path"], self.path.name)
        self.assertNotIn(self.path.parent.name, json.dumps(report, allow_nan=False))
        line_page, text_page = report["pages"]
        self.assertEqual(line_page["stats"]["line_ink_hits"], 1)
        hit, = line_page["line_ink_hits"]
        self.assertEqual(hit["direction"], "horizontal")
        self.assertGreater(hit["ink_pixels"], 0)
        self.assertAlmostEqual(hit["ink_mm2"], hit["ink_pixels"] * (25.4 / 480)**2, places=5)
        self.assertEqual(text_page["stats"]["text_ink_hits"], 1)
        pair, = text_page["cross_text_pairs"]
        self.assertEqual({pair["text"], pair["other"]}, {"123", "456"})
        self.assertGreater(pair["ink_pixels"], 0)
        shifted = inspect_pdf(self.path, off=(5, 7), full=True)["pages"][0]
        self.assertEqual(shifted["line_ink_hits"][0]["ink_pixels"], hit["ink_pixels"])
        self.assertAlmostEqual(shifted["text"][0]["bbox"][0], hit["box_mm"][0] - 5)
        self.assertAlmostEqual(shifted["vectors"][0]["a"][1], hit["line_mm"][0][1] - 7)
        self.assertEqual(before, self.path.read_bytes())

    def test_hollow_glyph_and_numeric_gap(self):
        self.canvas.drawString(40, 100, "1   2")
        self.canvas.line(51, 95, 51, 115)
        self.canvas.showPage()
        self.canvas.setFont("Helvetica", 40)
        self.canvas.drawString(40, 100, "O")
        self.canvas.line(53, 114, 57, 114)
        gap, hollow = self.pages()
        for page, key in ((gap, "in_text_gap"), (hollow, "near_glyph")):
            self.assertEqual(page["stats"][key], 1)
            self.assertEqual(page[key][0]["ink_pixels"], 0)
            self.assertFalse(page["line_ink_hits"])

    def test_blank_outlines_and_scan(self):
        self.canvas.showPage()
        self.canvas.circle(100, 110, 10)
        self.canvas.showPage()
        self.canvas.drawInlineImage(Image.new("RGB", (10, 10), "black"), 10, 20)
        blank, outlines, scan = self.pages()
        for page in (blank, outlines, scan):
            self.assertEqual(page["stats"]["text_objects"], 0)
            self.assertIn("outlined", " ".join(page["warnings"]))
        self.assertGreater(outlines["stats"]["segments"], 1)
        self.assertIn("Raster", " ".join(scan["warnings"]))

    def test_invisible_text_is_ignored(self):
        text = self.canvas.beginText(40, 100)
        text.setTextRenderMode(3)
        text.textLine("hidden")
        self.canvas.drawText(text)
        self.canvas.showPage()
        self.canvas.setFillAlpha(0)
        self.canvas.drawString(40, 100, "hidden")
        self.canvas.showPage()
        self.canvas.setFillGray(1)
        self.canvas.drawString(40, 100, "hidden")
        for page in self.pages(full=True):
            self.assertFalse(page["text"])
            self.assertIn("Invisible", " ".join(page["warnings"]))

    def test_translated_form_and_offset_crop_box(self):
        self.canvas.beginForm("label")
        self.canvas.drawString(40, 100, "123")
        self.canvas.line(35, 104, 70, 104)
        self.canvas.endForm()
        self.canvas.translate(80, 10)
        self.canvas.doForm("label")
        self.canvas.showPage()
        self.canvas.setCropBox((10, 10, 190, 170))
        self.canvas.drawString(40, 100, "123")
        self.canvas.line(35, 104, 70, 104)
        form, crop = self.pages()
        for page, x in ((form, 115), (crop, 25)):
            hit, = page["line_ink_hits"]
            self.assertAlmostEqual(hit["line_mm"][0][0], x * 25.4 / 72, places=3)
            self.assertGreater(hit["ink_pixels"], 0)

    def test_anisotropic_stroke_has_conservative_bounds_and_actual_ink(self):
        self.canvas.scale(1, 4)
        self.canvas.drawString(40, 20, "123")
        self.canvas.setLineWidth(4)
        self.canvas.line(30, 19, 70, 19)  # Y scale makes the horizontal stroke 16 pt wide.
        self.canvas.line(38, 16, 38, 34)  # The vertical stroke remains 4 pt wide.
        page, = self.pages()
        hit, = page["line_ink_hits"]
        self.assertEqual(hit["direction"], "horizontal")
        self.assertAlmostEqual(hit["width_mm"], 16 * 25.4 / 72, places=3)
        self.assertGreater(hit["ink_pixels"], 0)
        near, = page["near_glyph"]
        self.assertEqual(near["direction"], "vertical")
        self.assertEqual(near["ink_pixels"], 0)

    def test_page_rotation_skips_ink_checks(self):
        self.canvas.setPageRotation(90)
        self.canvas.drawString(40, 100, "123")
        self.canvas.line(35, 104, 70, 104)
        page, = self.pages()
        self.assertIn("Rotated", " ".join(page["warnings"]))
        self.assertEqual(page["stats"]["chars"], 3)
        self.assertFalse(page["line_ink_hits"])

    def test_large_page_limits_bitmap_allocations(self):
        self.canvas.setPageSize((3370, 2384))
        self.canvas.setFont("Helvetica", 36)
        self.canvas.drawString(1600, 2000, "123456789")
        self.canvas.line(1590, 2012, 1800, 2012)
        create = engine.pdf.PdfBitmap.new_native

        def checked(width, height, *args, **kwargs):
            self.assertLessEqual(max(width, height), 1536)
            return create(width, height, *args, **kwargs)

        with patch.object(engine.pdf.PdfBitmap, "new_native", side_effect=checked) as bitmap:
            page, = self.pages(dpi=1600)
        self.assertGreater(bitmap.call_count, 2)
        self.assertEqual(page["stats"]["line_ink_hits"], 1)

    def test_bad_file_and_parameters(self):
        with self.assertRaises(FileNotFoundError):
            inspect_pdf(self.path)
        self.path.write_bytes(b"invalid")
        with self.assertRaisesRegex(ValueError, "PDF"):
            inspect_pdf(self.path)
        for dpi in (179, 1601, 480.5, True):
            with self.assertRaisesRegex(ValueError, "dpi"):
                inspect_pdf(self.path, dpi=dpi)
        for off in ((1,), (0, float("nan")), (1, "2")):
            with self.assertRaisesRegex(ValueError, "Origin"):
                inspect_pdf(self.path, off=off)


if __name__ == "__main__":
    unittest.main()
