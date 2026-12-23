# Tolerance review · 公差复核

**Can a 0.10 mm gap become interference?** The three nominal sizes in the
[stack example](../examples/tolerance/stack.json) look fine together. One
allowed combination gives `29.95 − 22.02 − 7.95 = −0.02 mm`. DimSift returns
the dimensions behind both extremes so another engineer can reproduce them.

**名义间隙 0.10 mm，为什么装配时可能干涉？** 壳体取下限，内件和垫片取上限，
就会得到 −0.02 mm。下面三个算例共用一组虚构尺寸，分别检查自由组合、调整公差和
有配选约束的组合。计算结果只适用于已录入的条件，均保留 `release: false`。

## Try three cases · 三个算例

Run from the repository root with Python 3.10 or later. The calculation code
uses the standard library. All examples are synthetic, with lengths in mm.

```sh
python -m dimsift.tolerance examples/tolerance/stack.json --pretty
python -m dimsift.tolerance examples/tolerance/allocate.json --pretty
python -m dimsift.tolerance examples/tolerance/witness.json --pretty
```

| Model · 模型 | Assumption · 条件 | Range · 间隙范围 (mm) |
| --- | --- | --- |
| [stack](../examples/tolerance/stack.json) | Independent intervals · 各尺寸可自由组合 | −0.02 … 0.22 |
| [allocate](../examples/tolerance/allocate.json) | Hold insert fixed, share the remaining budget 2∶1 · 保留内件，重新分配 | 0.02 … 0.18 |
| [witness](../examples/tolerance/witness.json) | Require `7.98 ≤ housing − insert ≤ 8.02` · 另有配选约束 | 0.03 … 0.17 |

The target is 0.02 to 0.18 mm inclusive. Allocation changes the housing to
30 ± 0.04 and the shim to 7.90 ± 0.02. Both limits are touched, leaving zero
reserve. The third row keeps the original widths and requires a separately
enforced pairing rule. Add it only when there is evidence for that rule.

第二行的两端余量都为零。实际修订时应根据加工与检测能力确定可实现的数值，圆整后
重新验算。第三行沿用原尺寸范围，只有配选规则确实存在并执行时，该结果才有意义。
如果没有装配目标，`stack` 可省略 `limits`，此时仅给极限、组合、中点和各项贡献，
不输出是否达标及余量。其他需要目标的工具仍须传入限值。

## Interface · 调用

```python
from dimsift.tolerance import calculate

request = {
    "tool": "stack",
    "data": {"variables": {"depth": [12.1, 12.2], "height": [12, 12.05]},
             "terms": {"depth": 1, "height": -1}},
}
print(calculate(request)["result"]["minimum"])  # 0.05
```

- `python -m dimsift.tolerance --list` describes all inputs. Use `-` for one
  UTF-8 JSON request on stdin. A completed calculation exits `0` even if a
  limit was crossed. Check the result fields. Malformed input exits `2`.
- `stack` accepts `offset + Σ(coefficient × dimension)`. Use each physical
  dimension once and combine repeated terms. Omit `limits` to compute the
  range without a target. Missing limits suppress `within_limits` and both
  margins. `midpoint` is the arithmetic center of the range.
- Supply finite numeric inputs with at most 12 decimal places and absolute
  value up to 10⁹. The CLI rejects duplicate keys and files over 1 MiB.
  Linear comparisons use rational arithmetic. JSON numbers are rounded for
  display. Recheck a rounded proposal before relying on it.

## Eight tools · 八种检查

| Request | Interpretation and limits · 解释与边界 |
| --- | --- |
| [fit](../examples/tolerance/fit.json) | Signed hole minus shaft diameters. Subtract half the position diameter and the other radial error from half the minimum clearance. 输入孔轴极限尺寸，位置度直径折半一次。示例的单边净隙只有 0.002 mm。 |
| [stack](../examples/tolerance/stack.json) | Independent linear intervals. `minimum_case` and `maximum_case` are the two corner assignments. 确定各尺寸的正负方向，同一尺寸重复出现时先合并系数。 |
| [allocate](../examples/tolerance/allocate.json) | Weighted dimensions keep their midpoints. Divide each share by absolute sensitivity. Unweighted bands stay fixed. 按权重分配可用半宽，原宽度允许变大。可用量为负时无解。 |
| [witness](../examples/tolerance/witness.json) | Intersect closed linear bands inside a bounded box. Up to 5 dimensions, 12 extra bands and 5,000 candidate intersections. Returns exact fractional witnesses. 约束矛盾会返回 `feasible: false`，不能当作满足要求。 |
| [measurement](../examples/tolerance/measurement.json) | Compare each reading ± supplied expanded uncertainty against closed limits. A partially overlapping interval is undecided. 统一扩展不确定度，完全落入为区间内，完全分离为区间外，其余待判。 |
| [capability](../examples/tolerance/capability.json) | Pp/Ppk use overall sample SD with divisor `n−1`. Cp/Cpk also require a positive within-process sigma, observed spread and explicit stability, independence and normality assumptions. 样本只供试算，组内标准差需另有来源，程序不验证假设或样本充分性。 |
| [datum](../examples/tolerance/datum.json) | Count the independent rows `[n, r × n]` of maintained frictionless contacts. Nominal 3-2-1 contact adds ranks 3, 2, 1. 理想平面接触的秩不能说明夹紧稳定性、微小偏差敏感性或定位重复性。 |
| [gdt](../examples/tolerance/gdt.json) | For a fixed cylindrical zone use `2 max √(dx² + dy²)` across sampled axial stations. Compare datum order separately. 位置度既要看数值，也要单独检查基准次序和直径符号。 |

**Two more geometry cases** · [Parallelism](../examples/tolerance/parallelism.json)
uses heights in a supplied datum frame. Each surface spans 0.01 mm, but the
combined span is 0.03 mm. [Flatness](../examples/tolerance/flatness.json)
searches for the narrowest pair of parallel planes enclosing 4–10 points
with free orientation. 平行度要区分独立带和共用带。平面度不引用基准。
有限测点无法替代整面检验。

All controls require an explicit model. These tools cannot extract tolerances
from PDF text, validate an alignment, apply material-condition modifiers,
select a standard fit class or certify a drawing. Use the
[review skill](../skills/tolerance-review/SKILL.md) to record assumptions and
separate numerical findings from open drawing questions.

## Local MCP · 本地调用

```sh
python -m pip install ".[mcp]"
python -m dimsift.tolerance.mcp
```

Configure a stdio client to run the installed interpreter with arguments
`["-m", "dimsift.tolerance.mcp"]`. Names are prefixed with `tolerance_`.
For `tolerance_stack` pass `{"data": {...}}` using the `data` object in the
example. MCP accepts inline data only. No CAD installation is needed.

```sh
python -m unittest discover -s tests -p "test_tolerance*.py" -v
```

With the optional SDK installed this includes a local MCP round trip.
未安装 SDK 时跳过 MCP 通信测试，其他测试照常运行。
