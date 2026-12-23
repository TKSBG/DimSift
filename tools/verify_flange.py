"""Cross-check the DS-001 tutorial PDFs with their STEP solid (see docs/geometry.md)."""

from __future__ import annotations

import argparse
from collections import defaultdict
from math import dist, isclose, pi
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
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

from dimsift.engine import inspect_pdf

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "flange"
# Paper coordinates in mm for the fixed, full-size DS-001 layout.
FACE_X, AXIS_Y, REAR_X = 303, 160, 169
OUTLINE_WIDTH = 0.50


def children(shape, kind):
    explorer = TopExp_Explorer(shape, kind)
    while explorer.More():
        yield explorer.Current()
        explorer.Next()


def read_model(path):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or reader.TransferRoots() != 1:
        raise ValueError(f"Could not transfer a single STEP root from {path}")
    part = reader.OneShape()
    if len(list(children(part, TopAbs_SOLID))) != 1 or not BRepCheck_Analyzer(part).IsValid():
        raise ValueError("Expected one valid STEP solid")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(part, props)
    # DS-001 nominal volume in cubic mm, from the annular sections and bolt holes.
    if not isclose(props.Mass(), 236744 * pi, rel_tol=1e-8):
        raise ValueError(f"Unexpected DS-001 volume: {props.Mass():.3f} mm^3")
    print(f"{path.name}: one valid solid, {props.Mass():.3f} mm^3")
    return part


def circle_key(x, y, diameter):
    return round(x, 2), round(y, 2), round(diameter, 2)


def model_circles(part):
    """For this part every distinct projected rim appears in the nose view."""
    rims = set()
    for edge in children(part, TopAbs_EDGE):
        curve = BRepAdaptor_Curve(TopoDS.Edge_s(edge))
        if curve.GetType() == GeomAbs_Circle:
            circle = curve.Circle()
            if abs(circle.Axis().Direction().Z()) < 0.999999:
                raise ValueError("Unexpected tilted circle")
            centre = circle.Location()
            rims.add(circle_key(centre.X(), centre.Y(), 2 * circle.Radius()))
    return rims


def section_edges(part):
    """Look from +X toward the X=0 cut. Paper right is -Z and up is +Y."""
    box = BRepPrimAPI_MakeBox(gp_Pnt(-100, -100, -10), gp_Pnt(0, 100, 100)).Shape()
    rear = BRepAlgoAPI_Common(part, box).Shape()
    if rear.IsNull() or not BRepCheck_Analyzer(rear).IsValid():
        raise ValueError("Could not construct the rear half of DS-001")
    axes = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(1, 0, 0), gp_Dir(0, 0, -1))
    hlr = HLRBRep_Algo()
    hlr.Add(rear)
    hlr.Projector(HLRAlgo_Projector(axes))
    hlr.Update()
    hlr.Hide()
    view = HLRBRep_HLRToShape(hlr)
    for shape in (view.VCompound(), view.OutLineVCompound()):
        if shape.IsNull():
            continue
        BRepLib.BuildCurves3d_s(shape)
        for edge in children(shape, TopAbs_EDGE):
            curve = BRepAdaptor_Curve(TopoDS.Edge_s(edge))
            a, b = curve.FirstParameter(), curve.LastParameter()
            # Projected circular rims are sometimes returned as collinear splines.
            samples = [curve.Value(a + (b - a) * i / 8).Coord()[:2] for i in range(9)]
            xs, ys = zip(*samples)
            if max(xs) - min(xs) < 1e-5:
                yield (xs[0], min(ys)), (xs[0], max(ys))
            elif max(ys) - min(ys) < 1e-5:
                yield (min(xs), ys[0]), (max(xs), ys[0])
            else:
                raise ValueError("Unexpected non-axial section edge")


def merged_spans(edges):
    """Compare line coverage independent of edge splitting and traversal order."""
    groups = defaultdict(list)
    for a, b in edges:
        x, y = (round(v, 2) for v in a)
        u, v = (round(w, 2) for w in b)
        if (x, y) == (u, v):
            continue
        if x == u:
            groups["V", x].append(sorted((y, v)))
        elif y == v:
            groups["H", y].append(sorted((x, u)))
        else:
            raise ValueError(f"Unexpected oblique outline from {a} to {b}")
    result = set()
    for key, spans in groups.items():
        merged = []
        for lo, hi in sorted(spans):
            if merged and lo <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], hi)
            else:
                merged.append([lo, hi])
        result.update((*key, lo, hi) for lo, hi in merged)
    return result


def pdf_circle(points):
    xs, ys = zip(*points)
    centre = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    diameter = max(xs) - min(xs)
    # The CAD plot uses cubic arcs. DS-001 samples deviate by up to 0.0248 mm.
    if (abs(diameter - (max(ys) - min(ys))) > 0.003 or dist(points[0], points[-1]) > 0.003
            or any(abs(dist(centre, p) - diameter / 2) > 0.03 for p in points)):
        raise ValueError(f"Expected a circular outline at {centre}")
    return circle_key(centre[0] - FACE_X, centre[1] - AXIS_Y, diameter)


def read_plot(path):
    pages = inspect_pdf(path, full=True)["pages"]
    if len(pages) != 1 or pages[0]["paper_mm"] != [420, 297] or pages[0]["warnings"]:
        raise ValueError(f"{path.name}: expected one unrotated DS-001 A3 vector page")
    rings = defaultdict(list)
    section = []
    for edge in pages[0]["vectors"]:
        if edge["width"] != OUTLINE_WIDTH:
            continue
        a, b = edge["a"], edge["b"]
        if edge["curve"]:
            ring = rings[edge["obj"]]
            if ring and dist(ring[-1], a) > 0.003:
                raise ValueError(f"{path.name}: discontinuous circle at {a}")
            if not ring:
                ring.append(a)
            ring.append(b)
        elif 80 <= a[0] <= 174 and 65 <= a[1] <= 255:
            section.append([(x - REAR_X, y - AXIS_Y) for x, y in (a, b)])
    circles = {pdf_circle(points) for points in rings.values()}
    if len(circles) != len(rings):
        raise ValueError(f"{path.name}: duplicate circle outlines")
    return circles, merged_spans(section)


def verify(folder, step=None):
    part = read_model(step or folder / "flange.step")
    rims = model_circles(part)
    lines = merged_spans(section_edges(part))
    if len(rims) != 21 or len(lines) != 27:
        raise ValueError(f"Unexpected DS-001 reference: {len(rims)} circles, {len(lines)} spans")
    for name in ("before.pdf", "after.pdf"):
        circles, spans = read_plot(folder / name)
        for label, expected, actual in (("circles", rims, circles), ("spans", lines, spans)):
            if actual != expected:
                raise ValueError(
                    f"{name} {label} differ. Missing {sorted(expected - actual)}, "
                    f"extra {sorted(actual - expected)}"
                )
        print(f"{name}: {len(circles)} end-view circles and {len(spans)} section spans match")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=EXAMPLE, help="Directory of DS-001 files")
    parser.add_argument("--step", type=Path, help="Use a separately rebuilt DS-001 STEP file")
    args = parser.parse_args()
    try:
        verify(args.folder, args.step)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"DS-001 verification failed: {exc}\n")
