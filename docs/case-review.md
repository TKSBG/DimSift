# Three more drawing challenges · 新增案例读图记录

Open `demo.html` from the extracted directory. Select a part while keeping the same view. With marks off, try the question first. Use the revised PDF and STEP to check your answer. All dimensions are in mm. These are independent training examples.

| Part | First question | Model | Plots | Blank forms |
|---|---|---|---|---|
| DS-002 · Hollow spindle | Where is the nearer groove wall measured from? | [STEP](../examples/spindle/spindle.step) | [A](../examples/spindle/before.pdf) · [B](../examples/spindle/after.pdf) | [Process and inspection](../examples/spindle/workshop.pdf) |
| DS-003 · Fixture plate | Is 30 the total slot length? | [STEP](../examples/plate/plate.step) | [A](../examples/plate/before.pdf) · [B](../examples/plate/after.pdf) | [Process and inspection](../examples/plate/workshop.pdf) |
| DS-004 · Twin-bore link | Which through hole gets the larger recess? | [STEP](../examples/link/link.step) | [A](../examples/link/before.pdf) · [B](../examples/link/after.pdf) | [Process and inspection](../examples/link/workshop.pdf) |

## Independent reading · 独立读图

Fresh AI readers saw only the B prints, one reader for the plate and another for the spindle and link. The notes below summarise their reconstruction and comparison with the model. No shop measurements were made.

### DS-002 · 空心阶梯轴

The right face locates the near wall at 35±0.05. With a 7±0.05 wide groove, the far wall is nominally 42 away. The 54 long land is derived from 206 − 86 − 24 − 7 − 35. Its worst-case interval is 53.70–54.30 under independent limit stacking. The drawing supplies no assembly criterion for that land.

右端面到槽右壁为 35±0.05，槽宽 7±0.05。左壁到右端面的名义距离是 42。Φ24 直孔轴线为 A，孔圆柱度 0.01，两端轴颈相对 A 的径向圆跳动各 0.02。Φ60 段长 54 是尺寸链推算值，极限叠加为 ±0.30，适用性取决于装配要求。

### DS-003 · 槽孔定位板

The 30±0.05 is the distance between arc centres. Adding the 16±0.05 slot width gives 46 nominal overall. The second slot's X is 35 + 110. The upper centres' Y is 43 + 30. X and Y are a reading aid from the lower-left of the plan. Datum A is the bottom face through the thickness.

以俯视图左下角为读图原点，两槽的 X 为 35、145，端圆心 Y 为 43、73。四角孔的 X 为 20、160，Y 为 18、98。中央孔 Φ44 上偏差 +0.03、下偏差 0。右槽 X 和上端 Y 均由两个尺寸推得，不能直接沿用单个尺寸的 ±0.05。底面 A 与平面图中的下边是两个不同要素。

### DS-004 · 双孔连杆

The left Ø36 bore pairs with a Ø50 counterbore, the right Ø24 with Ø38. Both depths are 6±0.05 from the same face. Two R36 ends and 132±0.05 bore spacing give nominal overall dimensions of 204 × 72. The teaching print leaves quantitative coaxiality and bore orientation criteria open.

两个锪孔分别深 6±0.05，均由上表面量取。底面 A 平面度 0.03，上表面对 A 平行度 0.04。132 是孔距，204 和 72 是推算的外形名义尺寸。图中没有给出锪孔与直孔的定量同轴要求，也没有给出孔轴对 A 的垂直度限值。

## How to read the counters · 如何理解计数

| Revision A | Line/text | Text/text | Revision B |
|---|---:|---:|---:|
| DS-001 | 3 | 1 | 0 |
| DS-002 | 4 | 0 | 0 |
| DS-003 | 3 | 0 | 0 |
| DS-004 | 3 | 1 | 0 |

The count is per detected PDF object pair. A single stroke may cross both a diameter and a separate tolerance object. In DS-004 the redundant note about equal recess depths overlaps the radius callout in A. B retains the two-place depth dimension and the machining-side requirement while removing this duplicate. The markers track text objects, not independent design errors.

按相交的 PDF 对象对计数。DS-002 的 Φ50 和偏差、DS-004 的 Φ36 和下偏差均可能被同一条线同时碰到。A 版合计 15 个候选，不能据此推断有 15 个独立的设计错误。B 版均未检出这两类碰撞。请逐项核对原图，检查器不做工艺放行。

[How the outlines were verified](case-geometry.md) · [First teaching case](blind-review.md)
