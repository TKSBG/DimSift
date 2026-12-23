"""Rebuild three teaching solids or validate them with --check (cadquery-ocp 7.9).

All dimensions are in mm. Run python tools/build_viewer.py --all afterwards
to refresh the browser previews. The PDF plots are supplied separately.
"""
from __future__ import annotations

import argparse
from math import degrees, hypot, isclose, pi
from pathlib import Path
import re

from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge, BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.GC import GC_MakeArcOfCircle
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Plane
from OCP.GProp import GProp_GProps
from OCP.IFSelect import IFSelect_RetDone
from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
from OCP.TopAbs import TopAbs_FACE, TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Vec

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def cylinder(x, y, diameter, bottom, top):
    axis = gp_Ax2(gp_Pnt(x, y, bottom), gp_Dir(0, 0, 1))
    return BRepPrimAPI_MakeCylinder(axis, diameter / 2, top - bottom).Shape()


def capsule(start, end, radius, bottom, top):
    """Extrude a stadium with two analytic semicircles and two straight sides."""
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    distance = hypot(dx, dy)
    ux, uy = dx / distance, dy / distance

    def point(u, v):
        return gp_Pnt(x + u * ux - v * uy, y + u * uy + v * ux, bottom)

    a, b = point(0, -radius), point(distance, -radius)
    c, d = point(distance, radius), point(0, radius)
    arc1 = GC_MakeArcOfCircle(b, point(distance + radius, 0), c).Value()
    arc2 = GC_MakeArcOfCircle(d, point(-radius, 0), a).Value()
    wire = BRepBuilderAPI_MakeWire()
    for args in [(a, b), (arc1,), (c, d), (arc2,)]:
        wire.Add(BRepBuilderAPI_MakeEdge(*args).Edge())
    face = BRepBuilderAPI_MakeFace(wire.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, top - bottom)).Shape()


def spindle():
    # Increasing drawing station from the left end is decreasing model Z.
    body = cylinder(0, 0, 48, 166, 206)
    for start, end, diameter in [(40, 86, 64), (86, 110, 86), (110, 164, 60),
                                 (164, 171, 44), (171, 206, 50)]:
        stage = cylinder(0, 0, diameter, 206 - end, 206 - start)
        body = BRepAlgoAPI_Fuse(body, stage).Shape()
    return BRepAlgoAPI_Cut(body, cylinder(0, 0, 24, -1, 207)).Shape()


def plate():
    body = BRepPrimAPI_MakeBox(180, 116, 20).Shape()
    body = BRepAlgoAPI_Cut(body, cylinder(90, 58, 44, -1, 21)).Shape()
    for x in (20, 160):
        for y in (18, 98):
            body = BRepAlgoAPI_Cut(body, cylinder(x, y, 12, -1, 21)).Shape()
    for x in (35, 145):
        tool = capsule((x, 43), (x, 73), 8, -1, 21)
        body = BRepAlgoAPI_Cut(body, tool).Shape()
    return body


def link():
    body = capsule((0, 0), (132, 0), 36, 0, 24)
    for x, bore, recess in [(0, 36, 50), (132, 24, 38)]:
        body = BRepAlgoAPI_Cut(body, cylinder(x, 0, bore, -1, 25)).Shape()
        body = BRepAlgoAPI_Cut(body, cylinder(x, 0, recess, 18, 25)).Shape()
    return body


# Reference measurements are independent of the construction operations.
# Cylinder signatures are X, Y, diameter, lower Z, upper Z, angular span (deg).
CASES = {
    "spindle": (spindle, "DS-002 Hollow stepped spindle",
                158719 * pi, (-43, -43, 0, 43, 43, 206),
                [(0, 0, d, lo, hi, 360) for d, lo, hi in [
                    (48, 166, 206), (64, 120, 166), (86, 96, 120), (60, 42, 96),
                    (44, 35, 42), (50, 0, 35), (24, 0, 206)]]),
    "plate": (plate, "DS-003 Slotted fixture plate",
              398400 - 15120 * pi, (0, 0, 0, 180, 116, 20),
              [(90, 58, 44, 0, 20, 360)]
              + [(x, y, 12, 0, 20, 360) for x in (20, 160) for y in (18, 98)]
              + [(x, y, 16, 0, 20, 180) for x in (35, 145) for y in (43, 73)]),
    "link": (link, "DS-004 Two-eye link",
             228096 + 16764 * pi, (-36, -36, 0, 168, 36, 24),
             [(0, 0, 72, 0, 24, 180), (132, 0, 72, 0, 24, 180),
              (0, 0, 36, 0, 18, 360), (0, 0, 50, 18, 24, 360),
              (132, 0, 24, 0, 18, 360), (132, 0, 38, 18, 24, 360)]),
}


def export(path, part, name):
    writer = STEPControl_Writer()
    if writer.Transfer(part, STEPControl_AsIs) != IFSelect_RetDone:
        raise ValueError("Could not transfer STEP solid")
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise ValueError("Could not write STEP")
    header = (f"FILE_NAME('{path.name}','2000-01-01T00:00:00',('DimSift'),"
              f"('DimSift'),'Open CASCADE','DimSift {name[:6]}','Training only');")
    data, count = re.subn(rb"FILE_NAME\s*\(.*?\);", header.encode("ascii"),
                          path.read_bytes(), flags=re.DOTALL)
    if count != 1:
        raise ValueError("Unexpected STEP header")
    data = re.sub(rb"Open CASCADE STEP translator [0-9. ]+", name.encode("ascii"), data)
    path.write_bytes(data)


def children(shape, kind):
    it = TopExp_Explorer(shape, kind)
    while it.More():
        yield it.Current()
        it.Next()


def bounds(shape):
    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape, box, False, False)
    return tuple(round(n, 5) for n in box.Get())


def verify(path, volume, envelope, cylinders):
    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or reader.TransferRoots() != 1:
        raise ValueError("Expected one STEP root")
    part = reader.OneShape()
    if len(list(children(part, TopAbs_SOLID))) != 1 or not BRepCheck_Analyzer(part).IsValid():
        raise ValueError("Expected one valid solid")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(part, props)
    if not isclose(props.Mass(), volume, rel_tol=1e-9) or bounds(part) != envelope:
        raise ValueError(f"Unexpected volume or bounds on {path.name}")
    actual = []
    for face in children(part, TopAbs_FACE):
        surface = BRepAdaptor_Surface(TopoDS.Face_s(face))
        if surface.GetType() == GeomAbs_Plane:
            continue
        if surface.GetType() != GeomAbs_Cylinder:
            raise ValueError("Only planar and cylindrical faces are expected")
        cyl = surface.Cylinder()
        if abs(cyl.Axis().Direction().Z()) < .9999999:
            raise ValueError("Tilted cylinder")
        p = cyl.Location()
        box = bounds(face)
        angle = degrees(surface.LastUParameter() - surface.FirstUParameter())
        actual.append(tuple(round(n, 5) for n in
                            (p.X(), p.Y(), cyl.Radius() * 2, box[2], box[5], angle)))
    if sorted(cylinders) != sorted(actual):
        raise ValueError(f"Unexpected cylinder geometry in {path.name}: {actual}")
    print(f"{path.name}: valid solid, {props.Mass():.3f} mm^3, "
          f"bounds and {len(actual)} cylindrical faces verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=EXAMPLES, help="Examples root directory")
    parser.add_argument("--check", action="store_true", help="Verify existing files without writing")
    parser.add_argument("--case", choices=CASES, help="Limit the operation to one part")
    options = parser.parse_args()
    for case in [options.case] if options.case else CASES:
        factory, label, volume, box, cylinders = CASES[case]
        path = options.out / case / (case + ".step")
        if not options.check:
            path.parent.mkdir(parents=True, exist_ok=True)
            export(path, factory(), label)
        verify(path, volume, box, cylinders)


if __name__ == "__main__":
    main()
