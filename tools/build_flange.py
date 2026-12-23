"""Rebuild and verify the teaching STEP model. The supplied PDFs were plotted in ZWCAD Mechanical."""
from __future__ import annotations

import argparse
from math import cos, pi, sin
from pathlib import Path

# Model coordinates in mm. Z = 0 is the back face, +Z points towards the nose.
OD, FLANGE = 180, 22
HUB, NOSE, PILOT, LENGTH = 96, 80, 16, 84
BORE, SOCKET, DEPTH = 52, 64, 12
COUNT, PCD, DRILL, CBORE, RECESS = 8, 146, 14, 22, 6
HOLES = [(PCD / 2 * cos(i * 2 * pi / COUNT), PCD / 2 * sin(i * 2 * pi / COUNT))
         for i in range(COUNT)]
DEFAULT_DIR = Path(__file__).resolve().parents[1] / "examples" / "flange"


def build_step(path: Path):
    """Export an analytic B-rep, reopen it, and check topology and volume."""
    import re
    from math import isclose

    from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Fuse
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepGProp import BRepGProp
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.GProp import GProp_GProps
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPControl import STEPControl_AsIs, STEPControl_Reader, STEPControl_Writer
    from OCP.TopAbs import TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt

    def cylinder(d, z0, z1, x=0, y=0):
        axis = gp_Ax2(gp_Pnt(x, y, z0), gp_Dir(0, 0, 1))
        return BRepPrimAPI_MakeCylinder(axis, d / 2, z1 - z0).Shape()

    # Through cutters extend beyond both faces to avoid coincident caps.
    shoulder = LENGTH - PILOT
    part = cylinder(OD, 0, FLANGE)
    part = BRepAlgoAPI_Fuse(part, cylinder(HUB, FLANGE, shoulder)).Shape()
    part = BRepAlgoAPI_Fuse(part, cylinder(NOSE, shoulder, LENGTH)).Shape()
    part = BRepAlgoAPI_Cut(part, cylinder(BORE, -1, LENGTH + 1)).Shape()
    part = BRepAlgoAPI_Cut(part, cylinder(SOCKET, LENGTH - DEPTH, LENGTH + 1)).Shape()
    for x, y in HOLES:
        part = BRepAlgoAPI_Cut(part, cylinder(DRILL, -1, FLANGE + 1, x, y)).Shape()
        tool = cylinder(CBORE, FLANGE - RECESS, FLANGE + 1, x, y)
        part = BRepAlgoAPI_Cut(part, tool).Shape()

    writer = STEPControl_Writer()
    if writer.Transfer(part, STEPControl_AsIs) != IFSelect_RetDone:
        raise RuntimeError("STEP transfer failed")
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise RuntimeError("STEP export failed")

    # Give the example stable, public metadata independent of the build host.
    data = path.read_bytes()
    header = (b"FILE_NAME('flange.step','2000-01-01T00:00:00',('DimSift'),"
              b"('DimSift'),'Open CASCADE','DimSift DS-001','Training only');")
    data, count = re.subn(rb"FILE_NAME\s*\(.*?\);", header, data, flags=re.DOTALL)
    if count != 1:
        raise RuntimeError("Unexpected STEP header")
    data = re.sub(rb"Open CASCADE STEP translator [0-9. ]+", b"DS-001 Stepped flange hub", data)
    path.write_bytes(data)

    reader = STEPControl_Reader()
    if reader.ReadFile(str(path)) != IFSelect_RetDone or reader.TransferRoots() != 1:
        raise RuntimeError("Could not reopen STEP")
    shape = reader.OneShape()
    solids = TopExp_Explorer(shape, TopAbs_SOLID)
    if not solids.More() or not BRepCheck_Analyzer(shape).IsValid():
        raise RuntimeError("No valid solid in STEP")
    solids.Next()
    if solids.More():
        raise RuntimeError("Multiple solids in STEP")
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    expected = pi / 4 * (
        OD**2 * FLANGE + HUB**2 * (shoulder - FLANGE) + NOSE**2 * PILOT
        - BORE**2 * (LENGTH - DEPTH) - SOCKET**2 * DEPTH
        - COUNT * (DRILL**2 * (FLANGE - RECESS) + CBORE**2 * RECESS)
    )
    if not isclose(props.Mass(), expected, rel_tol=1e-9):
        raise RuntimeError("STEP volume does not match the drawing")
    print(f"{path.name} verified: one valid solid, volume {props.Mass():.3f} mm^3")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_DIR)
    parser.add_argument("--step", action="store_true", help="Build the STEP file (default)")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    build_step(args.out / "flange.step")


if __name__ == "__main__":
    main()
