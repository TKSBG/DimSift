"""Analytic cases, enumeration checks and deliberate invalid inputs."""

import json
import math
import random
import unittest
from fractions import Fraction
from itertools import product
from pathlib import Path

from dimsift.tolerance import calculate, descriptions

EXAMPLES = Path(__file__).resolve().parents[1] / "examples" / "tolerance"


def sample(name):
    return json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def run(name, **changes):
    request = sample(name)
    request["data"].update(changes)
    return calculate(request)["result"]


class StackTests(unittest.TestCase):
    def test_all_examples_run_and_cover_tools(self):
        seen = set()
        for path in EXAMPLES.glob("*.json"):
            report = calculate(sample(path.stem))
            self.assertIs(report["release"], False)
            self.assertEqual(report["unit"], "mm")
            json.dumps(report, allow_nan=False)
            seen.add(report["tool"])
        self.assertEqual(set(descriptions()), seen)

    def test_clearance_lost_to_radial_errors(self):
        result = run("fit")
        self.assertEqual(result["diametral_clearance"], [0.03, 0.07])
        self.assertEqual(result["minimum_net_radial"], 0.002)
        self.assertEqual(result["fit"], "clearance")
        self.assertFalse(result["within_budget"])
        self.assertTrue(run("fit", required_radial=0.002)["within_budget"])

    def test_fit_boundaries(self):
        for shaft, kind in [
            ([5, 6], "clearance"),
            ([5, 7], "transition"),
            ([6, 6], "line_to_line"),
            ([6, 7], "interference"),
        ]:
            with self.subTest(shaft=shaft):
                self.assertEqual(run("fit", hole=[6, 6], shaft=shaft)["fit"], kind)

    def test_signed_stack_corners(self):
        report = run("stack")
        self.assertEqual((report["minimum"], report["maximum"]), (-0.02, 0.22))
        self.assertEqual(report["maximum_case"], dict(housing=30.05, insert=21.98, shim=7.85))
        self.assertFalse(report["within_limits"])
        self.assertEqual(report["width_contributions"]["shim"], 0.1)

    def test_no_target_means_no_evaluation(self):
        request = sample("stack")
        del request["data"]["limits"]
        result = calculate(request)["result"]
        self.assertEqual((result["minimum"], result["maximum"]), (-0.02, 0.22))
        self.assertTrue({"lower_margin", "upper_margin", "within_limits"}.isdisjoint(result))
        for tool in ("allocate", "witness"):
            request = sample(tool)
            del request["data"]["limits"]
            with self.assertRaises(ValueError):
                calculate(request)

    def test_independent_bounds_against_cartesian_product(self):
        rng = random.Random(25)
        for _ in range(60):
            variables = {k: sorted(rng.sample(range(-4, 5), 2)) for k in "abcd"}
            terms = {k: rng.choice([-2, -1, 1, 2, 3]) for k in variables}
            offset = rng.randint(-5, 5)
            scores = [
                offset + sum(x * y for x, y in zip(corner, terms.values()))
                for corner in product(*variables.values())
            ]
            result = run("stack", variables=variables, terms=terms, offset=offset)
            self.assertEqual((result["minimum"], result["maximum"]), (min(scores), max(scores)))

    def test_allocation_holds_unweighted_band_fixed(self):
        result = run("allocate")
        self.assertEqual(result["half_widths"], {"housing": 0.04, "shim": 0.02})
        self.assertEqual(result["proposed"]["insert"], [21.98, 22.02])
        self.assertTrue(result["verified_stack"]["within_limits"])
        self.assertEqual(result["verified_stack"]["lower_margin"], 0)
        self.assertFalse(run("allocate", limits=[0.09, 0.11])["feasible"])

    def test_allocation_divides_by_sensitivity(self):
        result = run(
            "allocate", variables={"x": [1, 3]}, terms={"x": -2}, weights={"x": 3}, limits=[-5, -1]
        )
        self.assertEqual(result["half_widths"]["x"], 0.5)

    def test_coupled_bands_remove_invalid_corners(self):
        result = run("witness")
        self.assertEqual((result["minimum"], result["maximum"]), (0.03, 0.17))
        self.assertTrue(result["within_limits"])
        for name in ("minimum", "maximum"):
            point = {k: Fraction(v) for k, v in result[name + "_case_exact"].items()}
            pair = point["housing"] - point["insert"]
            self.assertLessEqual(abs(pair - 8), Fraction(1, 50))
            self.assertEqual(float(pair - point["shim"]), result[name])

    def test_equality_and_fractional_witness(self):
        result = run(
            "witness",
            variables={"x": [0, 1], "y": [0, 1]},
            terms={"x": 1},
            constraints=[
                {"terms": {"x": 3}, "offset": -1, "limits": [0, 0]},
                {"terms": {"x": 1, "y": 1}, "limits": [1, 1]},
            ],
        )
        self.assertEqual(result["vertices"], 1)
        self.assertEqual(result["maximum_case_exact"], {"x": "1/3", "y": "2/3"})
        self.assertFalse(result["within_limits"])

    def test_inconsistent_constraints_are_not_a_pass(self):
        result = run("witness", constraints=[dict(terms={"housing": 1}, limits=[0, 1])])
        self.assertEqual(result, dict(feasible=False, vertices=0))

    def test_box_without_constraints_matches_unconstrained(self):
        result = run("witness", constraints=[])
        self.assertEqual(result["vertices"], 8)
        for key in ("minimum", "maximum", "lower_margin", "upper_margin"):
            self.assertEqual(result[key], run("stack")[key])


class MeasurementTests(unittest.TestCase):
    def test_interval_overlap_is_undecided(self):
        report = run("measurement")
        self.assertEqual(report["counts"], dict(inside=2, outside=1, undecided=1))
        self.assertEqual(report["guarded_limits"], [9.985, 10.015])
        self.assertEqual(run("measurement", readings=[10.025])["counts"]["undecided"], 1)
        self.assertIsNone(run("measurement", expanded_uncertainty=0.1)["guarded_limits"])

    def test_capability_requires_separate_within_process_estimate(self):
        args = dict(samples=[9, 10, 11], limits=[7, 16], within_sigma=0.5)
        report = run("capability", **args)
        self.assertAlmostEqual(report["pp"], 1.5)
        self.assertAlmostEqual(report["ppk"], 1)
        self.assertIsNone(report["cpk"])
        report = run("capability", **args, stable=True, independent=True, normal=True)
        self.assertEqual((report["cp"], report["cpk"]), (3, 2))
        self.assertIsNone(run("capability", samples=[4, 4, 4])["pp"])


class GeometryTests(unittest.TestCase):
    def test_nominal_321_rank_and_redundant_contact(self):
        result = run("datum")
        self.assertEqual([row["added"] for row in result["sequence"]], [3, 2, 1])
        self.assertEqual(result["free_dof"], 0)
        contacts = sample("datum")["data"]["contacts"][:-1]
        contacts[1]["points"].append([35, 0, 10])
        result = run("datum", contacts=contacts)
        self.assertEqual((result["free_dof"], result["dependent_rows"]), (1, 1))

    def test_position_and_frame_review_are_separate(self):
        result = run("gdt", axis_errors=[[0.03, 0.04, 0], [-0.03, -0.04, 7]])
        self.assertTrue(result["sample_within_zone"])
        self.assertEqual(result["sampled_zone"], 0.1)
        self.assertIn("datum_order_mismatch", result["review"])
        self.assertIn("diameter_symbol_missing", result["review"])
        self.assertFalse(run("gdt")["sample_within_zone"])

    def test_common_parallelism_zone(self):
        self.assertFalse(run("parallelism")["sample_within_zone"])
        self.assertTrue(run("parallelism", common=False)["sample_within_zone"])

    def test_flatness_on_tilted_plane_and_regular_tetrahedron(self):
        plane = [[0, 0, 3], [1, 0, 4], [0, 1, 5], [1, 1, 6]]
        self.assertEqual(run("flatness", points=plane)["sampled_zone"], 0)
        tetra = [[1, 1, 1], [1, -1, -1], [-1, 1, -1], [-1, -1, 1]]
        self.assertEqual(run("flatness", points=tetra)["sampled_zone"], 2)

    def test_reject_invalid_or_ambiguous_data(self):
        for name, fields in [
            ("fit", dict(position_diameter=-1)),
            ("stack", dict(offset=math.inf)),
            ("stack", dict(offset=True)),
            ("stack", dict(limits=[2, 1])),
            ("stack", dict(limit=[1, 2])),
            ("allocate", dict(weights={"other": 1})),
            ("allocate", dict(weights={"shim": 0})),
            ("measurement", dict(readings=[])),
            ("capability", dict(stable="yes")),
            ("datum", dict(contacts=[dict(id="A", normal=[0, 0, 0], points=[[0, 0, 0]])])),
            (
                "datum",
                dict(contacts=[dict(id="A", normal=[0, 0, 1], points=[[0, 0, 0], [0, 0, 1]])]),
            ),
            ("gdt", dict(datums=["A", "A"])),
            ("parallelism", dict(common=1)),
            ("flatness", dict(points=[[i, i, i] for i in range(4)])),
            ("flatness", dict(datums=["A"])),
            (
                "witness",
                dict(
                    constraints=[dict(terms={"housing": 1}, limits=[0, 1])] * 12,
                    variables={k: [0, 1] for k in ["housing", "a", "b", "c", "d"]},
                    terms={k: 1 for k in ["housing", "a", "b", "c", "d"]},
                ),
            ),
        ]:
            with self.subTest(tool=name, data=fields), self.assertRaises(ValueError):
                run(name, **fields)


if __name__ == "__main__":
    unittest.main()
