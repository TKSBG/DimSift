"""Extract plane boundaries and rear-body projection as two distinct sets for a plain section.
Needs cadquery-ocp. Millimetres. Example: section_hlr.py model.step --normal 0 -1 0 --right 0 0 -1 --out cut.json
The plane normal points towards the observer. This tool does not interpret drafting conventions.
"""

import argparse, math, json, hashlib
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", type=Path)
    p.add_argument("--origin", nargs=3, type=float, default=[0, 0, 0])
    p.add_argument("--normal", nargs=3, type=float, required=True)
    p.add_argument("--right", nargs=3, type=float, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--samples", type=int, default=65)
    a = p.parse_args()
    if (
        a.out.exists()
        or a.out.suffix.lower() != ".json"
        or a.out.resolve() == a.step.resolve()
        or not 3 <= a.samples <= 1001
    ):
        p.error("expected a separate JSON output and 3..1001 samples")

    def dot(x, y):
        return sum(i * j for i, j in zip(x, y))

    def unit(v):
        l = math.hypot(*v)
        if not math.isfinite(l) or l < 1e-12:
            p.error("invalid axis")
        return [x / l for x in v]

    n = unit(a.normal)
    u = unit(a.right)
    o = a.origin
    if abs(dot(n, u)) > 1e-8 or not all(map(math.isfinite, o)):
        p.error("nonorthogonal or invalid input")
    v = [n[k - 2] * u[k - 1] - n[k - 1] * u[k - 2] for k in range(3)]
    from OCP.STEPControl import STEPControl_Reader
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_SOLID
    from OCP.TopExp import TopExp_Explorer
    from OCP.TopoDS import TopoDS
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Pln
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Section, BRepAlgoAPI_Common
    from OCP.BRepLib import BRepLib
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.HLRAlgo import HLRAlgo_Projector
    from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    reader = STEPControl_Reader()
    if (
        reader.ReadFile(str(a.step.resolve())) != IFSelect_RetDone
        or reader.TransferRoots() < 1
    ):
        raise ValueError("STEP transfer")
    sh = reader.OneShape()

    def children(m, t):
        it = TopExp_Explorer(m, t)
        while it.More():
            yield it.Current()
            it.Next()

    if (
        len(list(children(sh, TopAbs_SOLID))) != 1
        or not BRepCheck_Analyzer(sh).IsValid()
    ):
        raise ValueError("expected one valid solid")
    b = Bnd_Box()
    BRepBndLib.AddOptimal_s(sh, b, False, False)
    bb = b.Get()
    L = (
        2
        * math.hypot(*[max(abs(bb[k] - o[k]), abs(bb[k + 3] - o[k])) for k in range(3)])
        + 1
    )
    start = [o[i] - L * (u[i] + v[i] + n[i]) for i in range(3)]
    half = BRepPrimAPI_MakeBox(
        gp_Ax2(gp_Pnt(*start), gp_Dir(*n), gp_Dir(*u)), 2 * L, 2 * L, L
    ).Shape()

    def visible_plane(pt):
        d = [x - y for x, y in zip(pt.Coord(), o)]
        return [dot(d, u), dot(d, v)]

    def curves(obj, group, plane=False):
        if obj.IsNull():
            return
        BRepLib.BuildCurves3d_s(obj)
        for raw in children(obj, TopAbs_EDGE):
            c = BRepAdaptor_Curve(TopoDS.Edge_s(raw))
            m = a.samples
            pts = [
                c.Value(
                    c.FirstParameter()
                    + (c.LastParameter() - c.FirstParameter()) * i / (m - 1)
                )
                for i in range(m)
            ]
            xy = [visible_plane(pt) if plane else list(pt.Coord()[:2]) for pt in pts]
            if max(math.dist(q, xy[0]) for q in xy) < 1e-8:
                continue
            yield dict(group=group, curve=str(c.GetType()).split("_")[-1], points=xy)

    section = BRepAlgoAPI_Section(sh, gp_Pln(gp_Pnt(*o), gp_Dir(*n)), False)
    section.Build()
    cut = list(curves(section.Shape(), "section", True))
    if not cut:
        raise ValueError("plane does not cut the solid")
    keep = BRepAlgoAPI_Common(sh, half).Shape()
    if (
        keep.IsNull()
        or not BRepCheck_Analyzer(keep).IsValid()
        or not list(children(keep, TopAbs_SOLID))
    ):
        raise ValueError("invalid retained solid")
    proj = HLRBRep_Algo()
    proj.Add(keep)
    proj.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(*o), gp_Dir(*n), gp_Dir(*u))))
    proj.Update()
    proj.Hide()
    h = HLRBRep_HLRToShape(proj)
    result = dict(
        source_sha256=hashlib.sha256(a.step.read_bytes()).hexdigest(),
        units="mm",
        origin=o,
        toward_observer=n,
        right=u,
        up=v,
        section=cut,
    )
    for suffix, key in [("V", "visible"), ("H", "hidden")]:
        result[key] = [
            r
            for prefix, group in [
                ("", "sharp"),
                ("OutLine", "outline"),
                ("Rg1Line", "smooth"),
                ("RgNLine", "seam"),
            ]
            for r in curves(getattr(h, prefix + suffix + "Compound")(), group)
        ]
    if not result["visible"]:
        raise ValueError("empty projection")
    with a.out.open("x", encoding="utf8") as f:
        f.write(json.dumps(result, allow_nan=False, separators=(",", ":")))
    print({k: len(result[k]) for k in ("section", "visible", "hidden")})


if __name__ == "__main__":
    main()
