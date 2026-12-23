"""Exercise the same outputs used in the offline demo and packaged app."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from dimsift.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.file = self.folder / "图纸 & review.pdf"
        self.html = self.folder / "report.html"
        self.data = self.folder / "report.json"

    def inspect(self, *extra):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            return main(["inspect", str(self.file), "--html", str(self.html),
                         "--json", str(self.data), "--lang", "zh", *extra])

    def test_reports_and_existing_output(self):
        plot = Canvas(str(self.file), pagesize=(100, 100))
        plot.drawString(10, 50, "123")
        plot.line(5, 46, 80, 46)
        plot.save()
        self.data.write_bytes(b"keep")
        self.assertEqual(self.inspect(), 2)
        self.assertFalse(self.html.exists())
        self.assertEqual(self.data.read_bytes(), b"keep")
        self.assertEqual(self.inspect("--force"), 0)
        self.assertEqual(json.loads(self.data.read_text("utf-8"))["path"], self.file.name)
        html = self.html.read_text("utf-8")
        payload = html.split('type="application/json">', 1)[1].split("</script>", 1)[0]
        self.assertEqual(json.loads(payload)["lang"], "zh")
        self.assertIn("default-src 'none'", html)
        self.assertNotIn("%%DATA%%", html)
        self.assertNotIn(str(self.folder), html)
        self.assertIn(r"\u0026", html)

    def test_warning_takes_precedence_over_hit(self):
        plot = Canvas(str(self.file), pagesize=(100, 100))
        plot.drawString(10, 50, "123")
        plot.line(5, 54, 80, 54)
        plot.showPage()
        plot.showPage()
        plot.save()
        self.assertEqual(self.inspect(), 3)
        report = json.loads(self.data.read_text("utf-8"))
        self.assertEqual(report["exit_code"], 3)
        self.assertTrue(report["pages"][0]["line_ink_hits"])
        self.assertTrue(report["pages"][1]["warnings"])
