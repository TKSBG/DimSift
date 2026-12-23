"""Preflight explicit sheet proposals. Coordinates in paper mm from inner frame bottom left.
python plan_views.py proposals.json [--out result.json]
Each view needs a conservative annotated box, not just the projected outline.
Projection links use parent centers on basic orthogonal views, not shifted sections.
"""

from collections import Counter
import json, math, itertools, sys, argparse
from pathlib import Path


def box(b):
    if (
        len(b) != 4
        or not all(math.isfinite(z) for z in b)
        or b[0] >= b[2]
        or b[1] >= b[3]
    ):
        raise ValueError(b)
    return b


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2])
    dy = max(a[1] - b[3], b[1] - a[3])
    return max(dx, dy) if max(dx, dy) < 0 else math.hypot(max(0, dx), max(0, dy))


def inside(a, b):
    return b[0] <= a[0] and b[1] <= a[1] and b[2] >= a[2] and b[3] >= a[3]


def evaluate(task, c):
    W, H = c["inner"]
    frame = box([0, 0, W, H])
    issues = []
    hints = []
    checks = []
    required = set(task["features"])
    sizes = set(task["dimensions"])
    if not required or not sizes or not c["views"]:
        raise ValueError("empty inventory")
    if task["projection"] not in (1, 3):
        raise ValueError("projection")
    seen = Counter()
    dims = Counter()
    obj = {}
    views = {v["id"]: v for v in c["views"]}
    if len(views) != len(c["views"]):
        raise ValueError("duplicate view id")
    for v in [*c["views"], *c["reserved"]]:
        key = v["id"]
        b = box(v["box"])
        if key in obj:
            raise ValueError("duplicate box id")
        obj[key] = b
        if not inside(b, frame):
            issues.append(key + " 越出内框")
    for a, b in itertools.combinations(obj, 2):
        g = gap(obj[a], obj[b])
        if g < 0:
            issues.append(a + " 与 " + b + " 包络重叠")
        elif g < task.get("caution_gap", 0):
            hints.append(f"{a} 与 {b} 净距 {g:.2f}，按项目阈值复看")
    for k, v in views.items():
        visited = set()
        node = v
        while "parent" in node:
            if node["id"] in visited or node["parent"] not in views:
                raise ValueError("invalid or circular parent")
            visited.add(node["id"])
            node = views[node["parent"]]
        if "relation" in v and "parent" not in v:
            raise ValueError("missing parent")
        if v["scale"] <= 0 or not math.isfinite(v["scale"]):
            raise ValueError("scale")
        seen.update(set(v["features"]))
        dims.update(v.get("dimensions", []))
        x, y = v["at"]
        width, height = [v["scale"] * e for e in v["size"]]
        if not inside(
            box([x - width / 2, y - height / 2, x + width / 2, y + height / 2]), obj[k]
        ):
            issues.append(k + " 轮廓装不进标注包络")
        if "parent" in v:
            p = views[v["parent"]]
            i, j = p["at"]
            rel = v["relation"]
            if rel == "detail":
                if (
                    v["scale"] <= p["scale"]
                    or not v.get("source")
                    or v["scale"] != v.get("label_scale")
                ):
                    issues.append(k + " 详图缺取区或比例错误")
                else:
                    checks.append(
                        dict(
                            view=k, relative=v["scale"] / p["scale"], source=v["source"]
                        )
                    )
            elif rel in ("left", "right", "top", "bottom"):
                a, b = {
                    "left": (1, 0),
                    "right": (-1, 0),
                    "top": (0, -1),
                    "bottom": (0, 1),
                }[rel]
                if task["projection"] == 3:
                    a, b = -a, -b
                if (
                    abs((x - i) * b - (y - j) * a) > 0.01
                    or (x - i) * a + (y - j) * b <= 0
                    or v["scale"] != p["scale"]
                ):
                    issues.append(k + " 基本视图方向、对正或比例错误")
            elif rel in ("section", "auxiliary"):
                if not v.get("trace") or not v.get("label"):
                    issues.append(k + " 缺剖切或投射索引，若按规则省略须说明")
            else:
                raise ValueError(rel)
    for key, cnt, want in [("特征", seen, required), ("尺寸", dims, sizes)]:
        miss = sorted(want - cnt.keys())
        if miss:
            issues.append(key + "缺失 " + "、".join(miss))
        if key == "尺寸":
            dupe = [x for x in cnt if cnt[x] > 1]
            if dupe:
                issues.append("独立尺寸重复 " + "、".join(dupe))
            extra = set(cnt) - want
            if extra:
                hints.append("清单外尺寸 " + "、".join(sorted(extra)))
    for k, v in views.items():
        if not any(seen[f] == 1 for f in v["features"]):
            hints.append(k + " 无独占信息，比较删图并迁移标注方案")
    return dict(
        name=c["name"],
        acceptable=not issues,
        issues=issues,
        hints=hints,
        views=len(views),
        area=W * H,
        unique={
            k: [f for f in v["features"] if seen[f] == 1] for k, v in views.items()
        },
        checks=checks,
    )


def solve(task):
    if not task["candidates"] or len(set(c["name"] for c in task["candidates"])) != len(
        task["candidates"]
    ):
        raise ValueError("empty or duplicate proposal")
    rows = [evaluate(task, c) for c in task["candidates"]]
    viable = sorted(
        [r for r in rows if r["acceptable"]],
        key=lambda r: (r["views"], r["area"], len(r["hints"])),
    )
    return dict(
        suggested=viable[0]["name"] if viable else None,
        comparisons=rows,
        limits="按输入清单和预留包络筛选，比较图数、净图框面积、提示数。排序为项目偏好。实体、引线、字形、装配及标准适用性须另核。",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    try:
        z = solve(json.loads(a.input.read_text("utf-8-sig")))
    except (ValueError, TypeError, KeyError, OSError) as e:
        ap.error(str(e))
    result = json.dumps(z, ensure_ascii=False, indent=2)
    if a.out:
        if (
            a.out.exists()
            or a.out.resolve() == a.input.resolve()
            or a.out.suffix.lower() != ".json"
        ):
            ap.error("choose another JSON")
        with a.out.open("x", encoding="utf8") as f:
            f.write(result)
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(result)
    sys.exit(0 if z["suggested"] else 2)
