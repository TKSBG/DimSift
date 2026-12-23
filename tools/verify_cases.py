"""Compare the fixed 1:1 DS-002, DS-003 and DS-004 CAD plots to their STEP solids."""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from math import atan2, dist, isclose, pi, tau
from pathlib import Path

from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepLib import BRepLib
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.GeomAbs import GeomAbs_Circle
from OCP.GProp import GProp_GProps
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_Reader
from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

from dimsift.engine import inspect_pdf

if __package__:
    from .verify_flange import OUTLINE_WIDTH, children, merged_spans
else:
    from verify_flange import OUTLINE_WIDTH, children, merged_spans


EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
RADIAL_LIMIT = 0.02  # mm, PDF cubic approximation
JOIN_LIMIT = 0.003  # mm along the circumference
Point = tuple[float, float]


@dataclass(frozen=True)
class Layout:
    view_origin: Point
    section_origin: Point
    cut_y: float | None  # None selects the spindle's X=0 cut
    volume: float
    counts: tuple[int, int, int, int]  # circles, semicircles, view and section spans


CASES = {
    "spindle": Layout(
        (340, 155), (275, 155), None,
        pi / 4 * (48**2 * 40 + 64**2 * 46 + 86**2 * 24 + 60**2 * 54
                  + 44**2 * 7 + 50**2 * 35 - 24**2 * 206),
        (4, 0, 0, 26),
    ),
    "plate": Layout(
        (100, 97), (100, 247), 58,
        20 * (180 * 116 - pi * (22**2 + 4 * 6**2) - 2 * (16 * 30 + pi * 8**2)),
        (5, 4, 8, 10),
    ),
    "link": Layout(
        (124, 135), (124, 216), 0,
        24 * (132 * 72 + pi * 36**2) - pi * (18 * (18**2 + 12**2) + 6 * (25**2 + 19**2)),
        (4, 2, 2, 14),
    ),
}


@dataclass(frozen=True)
class Rim:
    centre: Point
    radius: float
    start: float  # counterclockwise, from +X
    half: bool

    def position(self, point):
        """Arc length from the start of this rim after radial projection."""
        angle = atan2(point[1] - self.centre[1], point[0] - self.centre[0])
        length = self.radius * ((angle - self.start) % tau)
        if min(length, self.radius * tau - length) < JOIN_LIMIT:
            return 0.0
        return length

    def check(self, intervals):
        cursor = 0.0
        for lo, hi in sorted(intervals):
            if abs(lo - cursor) > JOIN_LIMIT:
                raise ValueError(f"Gap or duplicate on {self} at arc length {cursor:.3f} mm")
            cursor = hi
        if abs(cursor - self.radius * (pi if self.half else tau)) > JOIN_LIMIT:
            raise ValueError(f"Missing or excess coverage on {self}")


def model(path, case):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or reader.TransferRoots() != 1:
        raise ValueError(f"Could not transfer one STEP root from {path}")
    solid = reader.OneShape()
    if len(list(children(solid, TopAbs_SOLID))) != 1 or not BRepCheck_Analyzer(solid).IsValid():
        raise ValueError("Expected one valid STEP solid")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(solid, props)
    if not isclose(props.Mass(), case.volume, rel_tol=1e-8):
        raise ValueError(f"Unexpected STEP volume {props.Mass():.3f} mm^3")
    print(f"{path.name}: one valid solid, {props.Mass():.3f} mm^3")
    return solid


def visible(part, origin, normal, right):
    """Project visible contours and sharp edges to paper coordinates."""
    hlr = HLRBRep_Algo()
    hlr.Add(part)
    hlr.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(), gp_Dir(*normal), gp_Dir(*right))))
    hlr.Update()
    hlr.Hide()
    view = HLRBRep_HLRToShape(hlr)
    rims, lines = [], []
    for shape in (view.VCompound(), view.OutLineVCompound()):
        if shape.IsNull():
            continue
        BRepLib.BuildCurves3d_s(shape)
        for edge in children(shape, TopAbs_EDGE):
            curve = BRepAdaptor_Curve(TopoDS.Edge_s(edge))
            start, stop = curve.FirstParameter(), curve.LastParameter()
            points = [curve.Value(start + (stop - start) * k / 8) for k in range(9)]
            xs = [origin[0] + p.X() for p in points]
            ys = [origin[1] + p.Y() for p in points]
            # Circular edges seen edge-on may be collinear splines.
            if max(xs) - min(xs) < 1e-5:
                lines.append(((xs[0], min(ys)), (xs[0], max(ys))))
            elif max(ys) - min(ys) < 1e-5:
                lines.append(((min(xs), ys[0]), (max(xs), ys[0])))
            elif curve.GetType() == GeomAbs_Circle:
                circle = curve.Circle()
                x = origin[0] + circle.Location().X()
                y = origin[1] + circle.Location().Y()
                half = isclose(stop - start, pi, abs_tol=1e-6)
                if not half and not isclose(stop - start, tau, abs_tol=1e-6):
                    raise ValueError("Expected full or semicircular STEP rims")
                angle = atan2(ys[4] - y, xs[4] - x) - pi / 2 if half else 0.0
                rims.append(Rim((x, y), circle.Radius(), angle, half))
            else:
                raise ValueError("Unexpected STEP outline")
    return rims, merged_spans(lines)


def reference(part, case):
    rims, plan = visible(part, case.view_origin, (0, 0, 1), (1, 0, 0))
    if case.cut_y is None:
        box = BRepPrimAPI_MakeBox(gp_Pnt(-100, -100, -10), gp_Pnt(0, 100, 300))
        normal, right = (1, 0, 0), (0, 0, -1)
    else:
        box = BRepPrimAPI_MakeBox(gp_Pnt(-100, case.cut_y, -10), gp_Pnt(300, 150, 100))
        normal, right = (0, -1, 0), (1, 0, 0)
    rear = BRepAlgoAPI_Common(part, box.Shape()).Shape()
    if rear.IsNull() or not BRepCheck_Analyzer(rear).IsValid():
        raise ValueError("Could not construct section half")
    curves, section = visible(rear, case.section_origin, normal, right)
    halves = sum(r.half for r in rims)
    counts = len(rims) - halves, halves, len(plan), len(section)
    if curves or counts != case.counts:
        raise ValueError(f"Unexpected model projection counts {counts}, expected {case.counts}")
    return rims, plan, section


def window(spans, rims=()):
    points = []
    for kind, fixed, lo, hi in spans:
        for value in (lo, hi):
            points.append((value, fixed) if kind == "H" else (fixed, value))
    for rim in rims:
        for delta in (-rim.radius, rim.radius):
            points.append((rim.centre[0] + delta, rim.centre[1] + delta))
    xs, ys = zip(*points)
    return min(xs) - 1, min(ys) - 1, max(xs) + 1, max(ys) + 1


def plot_edges(path, ref):
    pages = inspect_pdf(path, full=True)["pages"]
    if len(pages) != 1 or pages[0]["paper_mm"] != [420, 297] or pages[0]["warnings"]:
        raise ValueError("Expected a single unrotated A3 vector plot")
    rims, plan, section = ref
    boxes = window(plan, rims), window(section)
    for edge in pages[0]["vectors"]:
        if edge["width"] != OUTLINE_WIDTH:
            continue
        a, b = tuple(edge["a"]), tuple(edge["b"])
        # B-B indicators are also heavy strokes, but their midpoints lie outside.
        x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if any(left <= x <= right and bottom <= y <= top
               for left, bottom, right, top in boxes):
            yield a, b, edge["curve"]


def compare(edges, ref):
    """Check line coverage and the angle intervals occupied on each projected rim."""
    rims, plan, section = ref
    spans = merged_spans((a, b) for a, b, curve in edges if not curve)
    expected = plan | section
    if expected != spans:
        raise ValueError(f"Missing spans {sorted(expected - spans)}, extra {sorted(spans - expected)}")

    arcs = defaultdict(list)
    worst = 0.0
    for a, b, curve in edges:
        if not curve:
            continue
        matches = []
        for rim in rims:
            error = max(abs(dist(p, rim.centre) - rim.radius) for p in (a, b))
            if error <= RADIAL_LIMIT:
                matches.append((rim, error))
        if len(matches) != 1:
            raise ValueError(f"Expected a unique matching STEP arc at {a} to {b}")
        (rim, error), = matches
        worst = max(worst, error)
        lo, hi = sorted((rim.position(a), rim.position(b)))
        perimeter = tau * rim.radius
        if min(hi - lo, perimeter - (hi - lo)) > perimeter / 8:
            raise ValueError(f"Undersampled PDF curve at {a}")
        if hi - lo > perimeter / 2:  # The short segment crosses the zero-angle seam.
            arcs[rim].append((hi, perimeter))
            if lo:
                arcs[rim].append((0, lo))
        else:
            arcs[rim].append((lo, hi))
    for rim in rims:
        rim.check(arcs[rim])
    return worst


def counterexamples(edges, ref):
    """Perturb the extracted plot in memory. Leave both source files intact."""
    rims, _, section = ref

    def reject(label, modified):
        try:
            compare(modified, ref)
        except ValueError:
            return
        raise AssertionError(f"Missed counterexample: {label}")

    def alter_rim(rim, transform):
        return [(transform(a), transform(b), curve)
                if curve and abs(dist(a, rim.centre) - rim.radius) <= RADIAL_LIMIT
                else (a, b, curve) for a, b, curve in edges]

    circle = next(r for r in rims if not r.half)
    reject("shifted circle", alter_rim(circle, lambda p: (p[0] + 0.1, p[1])))
    # Remove the leftmost vertical edge of the section, including all its pieces.
    _, x, bottom, top = min(s for s in section if s[0] == "V")
    reject("missing section edge", [
        (a, b, curve) for a, b, curve in edges
        if curve or not all(round(u, 2) == x and bottom <= round(v, 2) <= top for u, v in (a, b))
    ])
    half = next((r for r in rims if r.half), None)
    if half:
        cx, cy = half.centre
        reject("semicircle on opposite side", alter_rim(half, lambda p: (2 * cx - p[0], 2 * cy - p[1])))
    return 3 if half else 2


def verify(folder, key, *, self_test=False, step_only=False):
    case = CASES[key]
    part = model(folder / f"{key}.step", case)
    ref = reference(part, case)
    full, half, plan, section = case.counts
    print(f"  STEP projection: {full} circles, {half} semicircles, "
          f"{plan} view spans and {section} section spans")
    if step_only:
        return
    for filename in ("before.pdf", "after.pdf"):
        try:
            edges = list(plot_edges(folder / filename, ref))
            worst = compare(edges, ref)
            print(f"  {filename}: outlines match, peak sampled radial error {worst:.5f} mm")
            if self_test:
                print(f"    {counterexamples(edges, ref)} counterexamples detected")
        except (OSError, ValueError) as exc:
            raise ValueError(f"{key}/{filename}: {exc}") from exc


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=EXAMPLES, help="Directory containing the cases")
    parser.add_argument("--case", choices=CASES, help="Check a single named example")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--self-test", action="store_true", help="Also exercise altered plot data")
    mode.add_argument("--step-only", action="store_true", help="Check solids and projections only")
    args = parser.parse_args()
    try:
        for key in ([args.case] if args.case else CASES):
            verify(args.root / key, key, self_test=args.self_test, step_only=args.step_only)
    except (OSError, ValueError, AssertionError) as exc:
        parser.exit(1, f"Case verification failed: {exc}\n")
