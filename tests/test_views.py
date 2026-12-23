"""Exercise the portable proposal validator with independent mutations."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "view-planning"


def run_script(name, *args):
    return subprocess.run(
        [sys.executable, "-B", SKILL / "scripts" / name, *args],
        capture_output=True, encoding="utf-8", timeout=60,
        env=dict(os.environ, PYTHONIOENCODING="cp1252"),
    )


class ViewTests(unittest.TestCase):
    def setUp(self):
        self.task = json.loads((SKILL / "assets" / "proposals.json").read_text(encoding="utf-8"))
        self.views = self.task["candidates"][-1]["views"]

    def compare(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "input.json"
            src.write_text(json.dumps(self.task), encoding="utf-8")
            return run_script("plan_views.py", src)

    def test_first_angle(self):
        p = self.compare()
        self.assertEqual(p.returncode, 0, p.stderr)
        result = json.loads(p.stdout)
        self.assertEqual(result["suggested"], "aligned")
        issues = result["comparisons"][0]["issues"]
        self.assertEqual(len(issues), 4)
        self.assertIn("hole-dia", " ".join(issues))

    def test_direction_and_duplicates(self):
        self.task["projection"] = 3
        self.assertEqual(self.compare().returncode, 2)
        self.views[1]["relation"] = "right"
        self.assertEqual(self.compare().returncode, 0)
        self.views[1]["dimensions"].append("length")
        self.assertEqual(self.compare().returncode, 2)

    def test_cycle(self):
        self.views[0].update(parent="end", relation="right")
        self.assertEqual(self.compare().returncode, 2)

    def test_non_orthogonal(self):
        p = run_script("section_hlr.py", "test.step", "--normal", "0", "1", "0",
                       "--right", "0", "1", "1", "--out", "never-created.json")
        self.assertEqual(p.returncode, 2)
        self.assertIn("nonorthogonal", p.stderr)

    @unittest.skipUnless(importlib.util.find_spec("OCP"), "install the geometry extra")
    def test_section(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "slice.json"
            p = run_script("section_hlr.py", ROOT / "examples/spindle/spindle.step",
                           "--normal", "0", "-1", "0", "--right", "1", "0", "0", "--out", path)
            self.assertEqual(p.returncode, 0, p.stderr)
            result = json.loads(path.read_text(encoding="utf-8"))
            self.assertTrue(result["section"])
            self.assertTrue(result["visible"])
            self.assertEqual(result["up"], [0, 0, 1])


if __name__ == "__main__":
    unittest.main()
