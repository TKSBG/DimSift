# 从视图布置到剖视缺线

[English walkthrough](#layout-and-section-review) · [中文首页](../README.zh-CN.md) · [出图规划 Skill](../skills/view-planning/SKILL.md)

**两幅视图的轮廓之间明明还剩 44 mm，为什么一标尺寸就挤到了一起？** 在这个[布图算例](../skills/view-planning/assets/proposals.json)中，主视和端视的标注预留区相交了 8 mm。把两图简单居中，也无法解决端视图漏标的孔径。

下文复现三个独立练习。先比较两套布图输入，再在通过的方案上试两个详图倍率，最后用另一件真实 STEP 核对剖视缺线。读者指定几何、标注清单和候选位置，脚本逐项核对。所有数据都可复算，这些练习没有测量使用技能前后的工作效率。

## 一　先决定每幅图要交代什么

从读图人要还原的零件出发。台肩的轴向长度在哪一视图最清楚？孔径和分布圆在哪一视图能读出真形？如果只凭画面定视图数，两个视图都可能画了同一个台阶，却都没有交代孔系。先在图外建立清单，再把每项要求分给具体视图。

从仓库根目录运行，Python 3.10 以上即可。结果写入一个新文件。

```sh
python skills/view-planning/scripts/plan_views.py skills/view-planning/assets/proposals.json --out layout.json
```

按以下顺序阅读或替换 [proposals.json](../skills/view-planning/assets/proposals.json) 的输入。

| 字段 | 该填什么 | 示例 |
|---|---|---|
| `features`、`dimensions` | 从设计要求独立整理的特征和控制尺寸标识，避免直接照抄现有标注 | 台肩、分布圆。总长、外径、分布圆直径和孔径 |
| `projection`、`inner`、`reserved` | 投影法、图框内可用宽高、标题栏等保留区域 | 第一角法 `1`，内框 290 × 185，标题栏 `[145, 0, 290, 40]` |
| `size`、`scale`、`at` | 模型投影宽高、图上倍率、纸面中心 | 主视图 112 × 54，1∶1，中心 (85, 100) |
| `box` | 轮廓、最外层尺寸、偏差、引线和文字合占的保守矩形，按 `[左, 下, 右, 上]` 填写 | 主视图 `[12, 55, 160, 152]` |
| `parent`、`relation` | 母视图与观察方向或表达方式 | `front` 的 `left` 表示从左看，第一角法放在母图右侧 |
| 视图内的 `features`、`dimensions` | 每幅图提供的可见依据和承担的独立尺寸 | 主视承担总长、外径。端视承担分布圆和孔径 |

`at`、`inner`、`box` 使用**图框内左下角**为原点的纸面毫米。`size` 是缩放前的模型毫米。PDF 审查采用**整张纸左下角**为原点。两套坐标交叉核对前先加上图框偏移，并核对纸张方向。

### 为什么一套方案报四项，另一套通过

[plan_views.py](../skills/view-planning/scripts/plan_views.py) 先算轮廓半宽 `size[0] × scale / 2` 和半高，用视图中心还原轮廓矩形，检查它是否完全落入 `box`。再把全部视图和保留区两两比较。

| 纸面检查 | `crowded` | `aligned` |
|---|---|---|
| 主视轮廓 X 范围 | 29～141 | 29～141 |
| 端视轮廓 X 范围 | 185～239，裸轮廓间距 44 | 203～257，裸轮廓间距 62 |
| 标注预留区 | 主视右边界 160，端视左边界 152，相交 8 | 端视左边界 178，净距 18 |
| 端视与标题栏 | 端视下边界 34，标题栏上边界 40，相交 6 | 端视下边界 50，净距 10 |
| 投影对正 | 两中心 Y 分别为 100、96，偏移 4 | 都是 100 |
| 尺寸归属 | 端视只有 `pitch`，遗漏 `hole-dia` | 分布圆直径及孔径均有归属 |

实际结果节选，完整输出还含独占特征、提示、面积和详图记录。

```text
suggested = aligned
crowded   acceptable = false
  front 与 end 包络重叠
  end 与 title 包络重叠
  end 基本视图方向、对正或比例错误
  尺寸缺失 hole-dia
aligned   acceptable = true   issues = []   hints = []
```

**再做三个小改动。** 另存输入，只留 `aligned`，每次从原方案重新开始。

- 只把端视 `box` 左边界由 178 改为 164，净距只剩 4 mm，低于示例的 `caution_gap = 6`。结果仍为 `acceptable = true`，同时出现复看提示。6 mm 是本算例的偏好。
- 只把投影法改为 `3`，保留当前端视的观察方向和位置，程序返回方向、对正或比例错误。基本视图必须处于约定一侧、同倍率，横向或纵向偏离相应对正轴超过 0.01 mm 就报错。该数值是程序比较阈值。
- 在端视 `dimensions` 再写一次 `length`，程序报独立尺寸重复。重复看到同一特征是允许的。若视图没有独占特征，程序只提示比较删图方案。仍需判断该图是否便于标注和复查。

任一轴分离时，两矩形间距按两轴非负间隔的平方和开方。两轴均相交才判为重叠。通过检查的方案按视图数、内框面积、提示数依次从小到大排序，平局沿用输入顺序。`suggested` 只是优先复看的候选。找不到可选方案时返回 `null`，退出码为 2。每项实际尺寸和引线是否清晰，必须在出图后核实。

## 二　把局部放大图放到多大

选一套便于读清圆弧和半径引线的倍率，同时保留母图上的取区边界、索引和标题比例。看似很空的左下角还需要容纳尺寸线、箭头和空白。下面用同一块预留区比较 2∶1 和 5∶1。

另存原始 JSON，保留 `aligned` 一套方案。给顶层 `features` 追加 `"fillet"`，给顶层 `dimensions` 追加 `"radius"`，在这套方案的 `views` 数组末尾追加以下对象。`front/A` 是演示用取区引用。

```json
{
  "id": "A", "parent": "front", "relation": "detail",
  "source": "front/A", "label_scale": 2,
  "size": [14, 8], "scale": 2, "at": [69, 26],
  "box": [38, 6, 100, 46],
  "features": ["fillet"], "dimensions": ["radius"]
}
```

用新文件替代命令中的输入路径。省略 `--out` 可直接看终端输出。下表每行从上述 2∶1 基线单独修改。

| 变动 | 纸面几何 | 实际结果 |
|---|---|---|
| 保持 2∶1 | 28 × 16，预留区 62 × 40 | 通过，`checks` 记录相对倍率 2 和 `front/A` |
| `scale` 和 `label_scale` 一起改成 5 | 70 × 40，宽度多 8 | `A 轮廓装不进标注包络` |
| 删除 `source` | 轮廓仍能放下 | `A 详图缺取区或比例错误` |
| 只把 `label_scale` 改成 3 | 图上是 2 倍，标称 3 倍 | 同一条取区或比例错误 |

只有详图倍率大于母图倍率、`source` 有值、标称比例与实际倍率相同，程序才记录相对倍率。**`source` 仅核对字段是否有值。** 即使填了 `front/A`，程序也无法证明母图上画了边界，或该边界确实圈住目标圆弧。剖视和辅助视图也只检查 `trace`、`label` 有无记录。打印后应按索引从母图找到局部，再从局部返回母图，核对边界、方向、比例、中心线、引线落点和说明。按实际字高选择能读清的较小倍率。

## 三　剖切面后方为什么还有两条线

打开 [DS-004 双孔连杆 B 版](../examples/link/after.pdf)，看 B-B 剖视中两个锪孔底部。件厚 24，锪孔由上表面向下 6。以底面为零，两个孔底都在 Z = 18 mm。只求剖切平面与实体的交线，会得到孔口两侧的材料边界。沿视线往里看，后半件孔底的可见边也会投到这条高度上。

先安装可选几何依赖，输出到新文件。输入为仓库内的[连杆单实体 STEP](../examples/link/link.step)。

```sh
python -m pip install ".[geometry]"
python skills/view-planning/scripts/section_hlr.py examples/link/link.step --origin 0 0 0 --normal 0 -1 0 --right 1 0 0 --out link-cut.json
```

[section_hlr.py](../skills/view-planning/scripts/section_hlr.py) 归一化指向观察者的法向 `n` 和向右轴 `u`，向上轴 `v = n × u`。这里向上为 +Z，保留 Y ≥ 0 的后半件。Open CASCADE 分别计算截交线，以及实体与保留侧相交后做消隐得到的可见边、隐藏边。该例输出 `section = 20`、`visible = 26`、`hidden = 10`。这些是三组采样曲线记录，交线与投影有重合，不能直接相加当作图线总数。

#### Read the cut

从输出中筛选整条曲线都在高度 18 的记录。保存为 `read_cut.py`，与 JSON 放在同一目录运行 `python read_cut.py`。

```python
from pathlib import Path
import json

data = json.loads(Path("link-cut.json").read_text(encoding="utf8"))
for name in ("section", "visible"):
    spans = []
    for edge in data[name]:
        points = edge["points"]
        if all(abs(y - 18) < 1e-6 for _, y in points):
            xs = [round(x, 3) for x, _ in points]
            spans.append((min(xs), max(xs)))
    print(name, sorted(spans))
```

| 在 Z = 18 看 X 范围，mm | 左孔 | 右孔 |
|---|---|---|
| `section` 的 4 段 | [−25, −18]、[18, 25] | [113, 120]、[144, 151] |
| `visible` 的 6 段 | 上述两段和 **[−18, 18]** | 上述两段和 **[120, 144]** |

左右通孔直径分别是 36 和 24。粗看截交线的缺口刚好等于孔径，很容易以为这些空白应该保留。按[该图 1∶1 布置](case-geometry.md)，剖视原点在纸面 (124, 216)。回读 B 版的矢量图，在 Y = 216 + 18 = **234 mm** 能找到两段相应的 0.50 mm 描边，分别从 X = 106 到 142、244 到 268。这样才能把缺线问题定位到图面。

**两个反例。** 将 `--right` 改为 `1 1 0` 会因向右轴与观察法向不正交而被拒绝。将 `--origin` 改为 `0 1000 0`，剖切面无法切到实体。每次测试需换新的输出文件名。另可运行 `python -m tools.verify_cases --self-test`，在三件六张图的固定布局中复现移孔、删线、半圆翻向等 16 个反例。

最终按出图比例检查实际引线和字形，运行 [PDF 检查](../README.zh-CN.md#检查自己的图)，再让[独立读者](../skills/blind-drawing-review/SKILL.md)只凭图纸还原特征。哪些边属于可见轮廓、是否省略隐藏线、如何画剖面线、波浪断裂线、特殊剖切和局部边界，都要结合具体表达方案和适用规则决定。布局检查器不会自动从任意 PDF 识别这些要素。

---

## Layout and section review

[English home](../README.md) · [View-planning skill](../skills/view-planning/SKILL.md) · [Sample proposals](../skills/view-planning/assets/proposals.json)

**The projected outlines have 44 mm of space between them. Why do the dimensions collide?** In the supplied example the space reserved for the two sets of annotations overlaps by 8 mm. Centring the pair would still leave the hole diameter unassigned.

The exercises below compare explicit proposals, test a hypothetical enlarged detail and trace missing edges on a separate STEP model. They illustrate the inputs and decisions involved. No productivity comparison was performed.

### 1. Decide what each view must communicate

Which view shows the shoulder length? Where can a reader recover the hole pattern in true shape? Build the feature and dimension inventories from design intent before copying annotations into a layout. Two plausible views can both show the same shoulder while leaving the hole size unspecified.

From the repository root, use Python 3.10+ and a fresh output path.

```sh
python skills/view-planning/scripts/plan_views.py skills/view-planning/assets/proposals.json --out layout.json
```

1. Set `features` and `dimensions` independently. This case has a shoulder and a bolt circle, plus length, outside diameter, bolt-circle diameter and hole diameter.
2. Choose `projection` (1 or 3), `inner` dimensions and `reserved` boxes. The example uses first angle, a 290 × 185 inner frame and a title block at `[145, 0, 290, 40]`.
3. For each view give its unscaled model `size`, drawing `scale`, projected centre `at` and a conservative `box` including the outer dimensions, leaders, deviations and text. Box order is left, bottom, right, top. Layout coordinates use paper mm from the **inner frame's lower left**. PDF reports use the **sheet's lower left**. Apply the frame offset and confirm orientation before comparing them.
4. Assign the features and independent dimensions to views. Link a child to its `parent`. A `left` relation means looking **from** the left. First angle places that end view to the right.

[The planner](../skills/view-planning/scripts/plan_views.py) multiplies the model extents by scale, halves the result and adds or subtracts each half from the projected centre. The resulting rectangle must fit inside the annotation box. All boxes, including reservations, are then compared in pairs.

| Check in paper mm | `crowded` | `aligned` |
|---|---|---|
| Front and end outlines along X | 29–141 and 185–239. Gap 44. | 29–141 and 203–257. Gap 62. |
| Annotation boxes | Front ends at 160, end view starts at 152. Overlap 8. | End view starts at 178. Gap 18. |
| Title block | End view starts at Y = 34, title ends at 40. Overlap 6. | End view starts at 50. Gap 10. |
| Projection | Centre heights 100 and 96. Offset 4. | Both centres at 100. |
| Dimension ownership | End view has `pitch` only. Missing `hole-dia`. | Both assigned. |

The first proposal returns four issues. The second returns empty `issues` and `hints` arrays, and `suggested` is `aligned`. Diagnostic messages are in Chinese. To isolate each check, keep only the aligned candidate and start each test from a fresh copy.

- Change only the end box's left edge to 164. Its 4 mm gap falls below the example's 6 mm caution threshold. This adds a hint but keeps the proposal eligible.
- Change only `projection` to 3. The end view now sits on the wrong side. Basic views must be on the correct side, have equal scales and align to within the script's 0.01 mm comparison threshold.
- Add `length` to the end view's dimension list. This duplicates an independent control. Repeated visible features are allowed. A view with no unique feature prompts a review of whether its annotations could move elsewhere.

Separated rectangles use the Euclidean length of the nonnegative axis gaps. Overlap on both axes produces an issue. Eligible candidates are sorted by view count, inner frame area and hint count, with input order breaking ties. These are project preferences. If none qualify, `suggested` is `null` and the script exits 2. Review the actual print before accepting any layout.

### 2. Choose a detail scale and preserve the source

Keep only `aligned`. Add `"fillet"` to the top-level feature list and `"radius"` to the dimension list. Append this object to the proposal's `views` array. Run the same command with the new JSON as input. Omit `--out` to print results.

```json
{
  "id": "A", "parent": "front", "relation": "detail",
  "source": "front/A", "label_scale": 2,
  "size": [14, 8], "scale": 2, "at": [69, 26],
  "box": [38, 6, 100, 46],
  "features": ["fillet"], "dimensions": ["radius"]
}
```

| Independent edit | Measured result |
|---|---|
| Use 2∶1 as supplied | The 28 × 16 outline fits the 62 × 40 box. The recorded relative scale is 2. |
| Change both scale fields to 5 | The 70 × 40 outline exceeds available width by 8 mm and fails. |
| Remove `source` | The detail fails even though its outline fits. |
| Change only `label_scale` to 3 | The label and actual scale disagree. |

The detail must enlarge its parent and provide a source and matching scale label. **A nonempty source field cannot establish that the parent actually has a boundary around the correct arc.** Sections and auxiliary views likewise require `trace` and `label` entries under this conservative check. Follow the index both ways on the print. Inspect the boundary, direction, centre lines, caption, radius leader and lettering at final size. Choose the smallest scale that communicates the required information clearly.

### 3. Recover the two missing counterbore edges

Open [DS-004, revision B](../examples/link/after.pdf) at section B-B. Both counterbores are 6 mm deep in a 24 mm thick link. Their floors lie at Z = 18 mm from the base. A plane intersection gives the material boundaries beside each opening. The retained body also has edges visible behind the cut.

```sh
python -m pip install ".[geometry]"
python skills/view-planning/scripts/section_hlr.py examples/link/link.step --origin 0 0 0 --normal 0 -1 0 --right 1 0 0 --out link-cut.json
```

[The section script](../skills/view-planning/scripts/section_hlr.py) normalises the observer-facing normal `n` and right axis `u`. Up is `n × u`. Here up is +Z and the retained half is Y ≥ 0. Open CASCADE intersects the plane with the solid, then removes hidden lines from a separate projection of the retained half. The result contains 20 section curves, 26 visible curves and 10 hidden curves. Records in different groups can coincide.

Run the [short Python listing in the Chinese walkthrough](#read-the-cut) beside `link-cut.json` to select curves whose sampled points all have height 18. The script prints these spans in model mm.

| At Z = 18 | Left bore | Right bore |
|---|---|---|
| Four `section` spans | [−25, −18] and [18, 25] | [113, 120] and [144, 151] |
| Six `visible` spans | Same two plus **[−18, 18]** | Same two plus **[120, 144]** |

The missing middle spans equal the 36 mm and 24 mm bore diameters. Empty gaps would look plausible if you only inspected the cutting plane. In the [known 1∶1 layout](case-geometry.md), the section origin is (124, 216) on paper. Reading the B plot confirms two corresponding 0.50 mm strokes at Y = **234 mm**, with X extents 106–142 and 244–268.

Use a fresh output name for each negative test. Setting `--right 1 1 0` makes the axes nonorthogonal. Setting `--origin 0 1000 0` moves the cut outside the part. Both fail. For a separate regression check run `python -m tools.verify_cases --self-test`. It detects 16 deliberate alterations across six fixed-layout plots, including shifted holes, deleted edges and reversed semicircles.

Check actual ink with the [PDF inspector](../README.md#check-your-own-drawing) and ask a [fresh reader](../skills/blind-drawing-review/SKILL.md) to reconstruct the part from the print. Select line conventions, hatching, breaks, omitted hidden lines, special cuts and detail boundaries under the applicable drafting rules. The proposal checker only sees the entries you supply.
