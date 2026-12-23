"""Cross-check a setup frame and its independent reference points, in mm."""

import argparse
import json
import math
from pathlib import Path


def need(condition, label):
    if not condition:
        raise ValueError(label)


def vector(x):
    return (
        isinstance(x, list)
        and len(x) == 3
        and all(type(a) in (int, float) and math.isfinite(a) for a in x)
    )


def frame(v):
    m = v["matrix"]
    b = v["offset"]
    need(len(m) == len(b) == 3 and all(len(a) == 3 for a in m), "变换尺寸")

    def dot(a, b):
        return sum(x * y for x, y in zip(a, b))

    for i in range(3):
        for j in range(3):
            need(abs(dot(m[i], m[j]) - (i == j)) < 1.0e-7, "非正交或含缩放")
    det = sum(
        m[0][i]
        * (
            m[1][(i + 1) % 3] * m[2][(i + 2) % 3]
            - m[1][(i + 2) % 3] * m[2][(i + 1) % 3]
        )
        for i in range(3)
    )
    need(
        v["kind"] in ["projection", "rigid"] and (det > 0 or v["kind"] == "projection"),
        "镜像不可声明为刚体装夹",
    )
    pts = v["witness"]
    need(len(pts) >= 4, "需原点与三向复核")
    vec = []
    for p, q in pts:
        need(len(p) == len(q) == 3, "见证点维数")
        need(math.dist([dot(r, p) + t for r, t in zip(m, b)], q) < 1.0e-6, "见证点错位")
        need(
            math.dist([dot(r, [x - y for x, y in zip(q, b)]) for r in zip(*m)], p)
            < 1.0e-6,
            "反算错位",
        )
        vec.append([x - y for x, y in zip(p, pts[0][0])])
    u, v, w = vec[1:4]
    vol = sum(
        u[i] * (v[(i + 1) % 3] * w[(i + 2) % 3] - v[(i + 2) % 3] * w[(i + 1) % 3])
        for i in range(3)
    )
    need(abs(vol) > 1.0e-10, "前四点不能共面")
    return round(det)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    try:
        spec = json.loads(args.source.read_text(encoding="utf-8-sig"))
        need(
            vector(spec["offset"]) and all(map(vector, spec["matrix"])),
            "expected 3D frame",
        )
        need(
            all(vector(a) and vector(b) for a, b in spec["witness"]),
            "expected pairs of 3D points",
        )
        det = frame(spec)
    except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
        parser.error(str(exc))
    print(
        json.dumps(
            dict(
                kind=spec["kind"],
                determinant=det,
                witness_count=len(spec["witness"]),
                consistent=True,
            )
        )
    )


if __name__ == "__main__":
    main()
