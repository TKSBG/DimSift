# Check DS-002, DS-003 and DS-004 against STEP

All three cases include two A3 plots of one nominal solid. Revision A has seeded
annotation problems. Revision B should preserve the same visible geometry.
The [verifier](../tools/verify_cases.py) compares both plots with the exported
solid by projecting it independently with Open CASCADE.

## Run from the repository root

Use a Python 3.12 virtual environment. The geometry dependency is optional for
normal DimSift inspection.

```sh
python -m pip install -e . "cadquery-ocp>=7.9,<7.10"
python tools/verify_cases.py --self-test
```

Use `--case spindle`, `--case plate` or `--case link` for one example.
Use `--root path/to/examples` to check a separate copy with the same directory
layout. Use `--step-only` to evaluate the models and projections without any
PDF comparison. Failures exit with a nonzero status.

| Example | Solid volume (mm³) | Full circles | Semicircles | Straight spans in first view | B-B spans |
|---|---:|---:|---:|---:|---:|
| [DS-002 · Spindle](../examples/spindle/spindle.step) | 498630.444 | 4 | 0 | 0 | 26 |
| [DS-003 · Slotted plate](../examples/plate/plate.step) | 350899.119 | 5 | 4 | 8 | 10 |
| [DS-004 · Link](../examples/link/link.step) | 280761.659 | 4 | 2 | 2 | 14 |

These counts are per plot. The verifier checks the locations and extents of
the spans and curves as well as their counts.

## How the comparison works

1. Read one STEP root, check for one valid solid, and compare the volume
   with an independent sum of basic shapes. The spindle has six cylindrical
   lands and a through bore. The plate's slots each remove a rectangle and
   two semicircular ends. For the link, the two counterbores replace the
   smaller holes over the upper 6 mm of the part.
2. Project the visible edges of the complete part looking from +Z. For B-B,
   cut the model first and repeat hidden-line removal on the retained half.
   This includes visible edges behind the cutting plane.
3. Read the PDF vector paths. Use the known 1:1 paper coordinates below,
   measured in millimetres from the lower-left corner. The view and section
   origins map the model coordinate origin onto the sheet.

| Case | First view origin | B-B origin | Retained half | B-B paper right, up |
|---|---|---|---|---|
| Spindle, left end view | (340, 155) | (275, 155) | X ≤ 0 | −Z, +Y |
| Plate, plan view | (100, 97) | (100, 247) | Y ≥ 58 | +X, +Z |
| Link, plan view | (124, 135) | (124, 216) | Y ≥ 0 | +X, +Z |

4. Select 0.50 mm vector strokes by the midpoint of each extracted segment,
   inside the projected bounds enlarged by 1 mm. These windows exclude the
   nearby heavy cutting-plane indicators. Round straight-line coordinates
   to 0.01 mm and merge touching or overlapping collinear spans.
5. Match sampled PDF curve endpoints to projected rims within 0.02 mm
   radially. Unwrap each segment on the circumference and compare coverage
   with the expected whole or half circle. A gap or overlap over 0.003 mm
   along the rim fails the check. An arc on the wrong side fails even when
   its radius and centre are correct. These thresholds account for cubic
   PDF approximations and rounded coordinates. They are file-comparison
   settings only.

With `--self-test` the script changes the extracted vectors in memory after
a successful match. It shifts one circle by 0.10 mm, removes the leftmost
vertical section edge, and, where present, flips a semicircle to the opposite
side. Each change must fail independently. Across both revisions the suite
checks 16 such changes. The files remain unchanged.

## Reading the results

This verifier is specific to these solid models, layouts, line widths and
axis-aligned cuts. It cannot identify arbitrary views or guarantee that all
extraneous marks were detected. It ignores hidden lines, thin annotations,
hatching and strokes outside the windows. Coincident straight strokes are
merged. Text, dimensions, datums, fits, surface requirements and machining
intent require separate checks. The drawings are teaching examples only.

For the original flange example, use the [DS-001 verifier](geometry.md).

## 中文速查

运行 `python tools/verify_cases.py --self-test` 可逐一检查三套 STEP 和六张图。
主视轮廓与 B-B 剖面分别比对。轴的端视图只比较从左端看得见的四个圆。
定位板的长圆槽还要核对两端圆弧的方向。连杆剖面应保留两处锪孔底部的可见边。
程序在内存中故意移孔、删线和翻转半圆，要求逐项检出差异，原文件保持不变。

表中数值按每张图单独统计。曲线偏差属于 PDF 路径近似误差，不能作为零件
加工公差。通过本项核对也不能证明标注完整、公差合理或满足加工要求。
