"""Check portable skill resources and the standalone radial allowance CLI."""

import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[1] / "skills"
MACHINING = SKILLS / "machining-review"
HEADER = (
    "feature,kind,stock_min_mm,stock_max_mm,"
    "final_min_mm,final_max_mm,offset_max_mm,required_mm\n"
)


def run_check(path):
    return subprocess.run(
        [sys.executable, "-B", "scripts/allowance.py", str(path)],
        cwd=MACHINING,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
        check=False,
    )


def rows(result):
    return list(csv.DictReader(io.StringIO(result.stdout)))


class SkillPackagingTests(unittest.TestCase):
    def test_local_resources_ship_inside_each_skill(self):
        for name in ("drawing-review", "blind-drawing-review", "machining-review", "view-planning", "tolerance-review"):
            skill = SKILLS / name
            self.assertEqual((skill / "LICENSE").read_bytes(), (SKILLS.parent / "LICENSE").read_bytes())
            entry = (skill / "SKILL.md").read_text(encoding="utf-8")
            for target in re.findall(r"\]\(([^)]+)\)", entry):
                with self.subTest(skill=name, resource=target):
                    resource = (skill / target).resolve()
                    self.assertIn(skill.resolve(), resource.parents)
                    self.assertTrue(resource.is_file(), resource)
                    self.assertGreater(resource.stat().st_size, 0)


class CoordinateTests(unittest.TestCase):
    def test_rotation_mirror_and_wrong_point(self):
        spec = json.loads((MACHINING / "assets/setup.json").read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "setup.json"

            def check(expected):
                path.write_text(json.dumps(spec), encoding="utf8")
                p = subprocess.run([sys.executable, "-B", "scripts/setup.py", path],
                                   cwd=MACHINING, capture_output=True, timeout=10)
                self.assertEqual(p.returncode, expected, p.stderr)

            check(0)
            spec["matrix"][2][2] = -1
            spec["witness"][3][1][2] = -5
            check(2)
            spec["kind"] = "projection"
            check(0)
            spec["witness"][-1][1][0] += 1
            check(2)


class AllowanceTests(unittest.TestCase):
    def run_csv(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock 余量.csv"
            path.write_bytes(content.encode("utf-8-sig"))
            return run_check(path)

    def test_passing_example_includes_exact_boundary(self):
        result = run_check("assets/allowance-pass.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        outside, inside = rows(result)
        self.assertEqual(outside["minimum_mm"], "0.35")
        self.assertEqual(outside["margin_mm"], "0.05")
        self.assertEqual(inside["minimum_mm"], "0.18")
        self.assertEqual(inside["margin_mm"], "0")
        self.assertEqual(inside["result"], "PASS")

    def test_counterexample_covers_insufficient_and_missing_stock(self):
        result = run_check("assets/allowance-fail.csv")
        self.assertEqual(result.returncode, 1, result.stderr)
        outside, inside = rows(result)
        self.assertEqual(outside["minimum_mm"], "0.25")
        self.assertEqual(outside["margin_mm"], "-0.05")
        self.assertEqual(inside["minimum_mm"], "-0.02")
        self.assertEqual(inside["margin_mm"], "-0.07")
        self.assertEqual([outside["result"], inside["result"]], ["FAIL", "FAIL"])

    def test_mixed_results_preserve_order_and_small_shortfall(self):
        result = self.run_csv(
            HEADER
            + '"轴,1",od,4.499999999999,5,3,4,0.05,0.2\n'
            + "A,bore,2,2.2,2.8,3,0,0.30\n"
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        first, second = rows(result)
        self.assertEqual(first["feature"], "轴,1")
        self.assertEqual(first["margin_mm"], "-0.0000000000005")
        self.assertEqual(first["result"], "FAIL")
        self.assertEqual(second["result"], "PASS")

    def test_plane_allowances_use_full_distance_on_both_sides(self):
        result = self.run_csv(HEADER + "A,face+,12.7,13,12,12.2,0.1,0.4\nB,face-,1,1.2,1.4,1.6,0.05,0.2\n")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual([r["minimum_mm"] for r in rows(result)], ["0.4", "0.15"])

    def test_invalid_inputs_do_not_emit_partial_reports(self):
        valid = HEADER + "A,od,10,11,8,9,0,0.1\n"
        for content in (
            "",
            HEADER,
            valid + "A,od,10,11,8,9,0,0.1\n",
            valid + "B,bore,10,11,8,9,,0.1\n",
            valid + "B,od,11,10,8,9,0,0.1\n",
            valid + "B,od,10,11,9,8,0,0.1\n",
            valid + "B,bore,0,2,3,4,0,0.1\n",
            valid + "B,od,10,11,8,9,-0.1,0.1\n",
            valid + "B,od,10,11,8,9,0,NaN\n",
            valid + "B,flat,10,11,8,9,0,0.1\n",
            valid + "B,od,10,11,8,9,0\n",
        ):
            with self.subTest(content=content):
                result = self.run_csv(content)
                self.assertEqual(result.returncode, 2)
                self.assertTrue(result.stderr)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
