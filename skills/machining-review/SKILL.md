---
name: machining-review
description: Review machining sequences, setup datums, tolerance transfer and first-piece inspection plans. Includes a local CSV check of worst-case radial stock on outside diameters and bores. Use for 工艺审查, 加工余量 or 首件检验 planning.
---

# Review a machining plan

## Trace requirements through operations

Use the [process and first-piece worksheet](assets/worksheet.md). Preserve the
drawing revision, units and actual upper and lower limits. Identify any
general tolerance that applies before treating an unqualified size as bounded.
Keep assumed process targets separate from drawing requirements.

1. Map each critical feature to the operation that creates it and the operation
   that can last change it. Include stress relief, coatings and deburring when
   relevant. Flag any surface used for location before it exists.
2. Identify how the setup locates and restrains the part. Check tool reach,
   exit clearance, remaining support, possible distortion on release and access
   for measurement. Tie each unresolved concern to a specific check.
3. For a linear transfer, write the signed dimension chain. For example,
   `C = A - B` gives the conservative interval `[Amin - Bmax, Amax - Bmin]`.
   Compare both ends with the drawing limits. Identify shared references and
   any correlated terms. Check form, orientation and position separately.
4. Link each inspection to its reference frame, instrument, measurement stage,
   locations and acceptance rule. Request evidence of measurement capability
   where it could change the decision. Leave readings blank until measured.

Return the supported conclusions, open assumptions, and the smallest change or
measurement that would resolve each significant risk. A calculated interval
alone cannot demonstrate process capability or release a part.

## Optional radial stock check

Run [allowance.py](scripts/allowance.py) with Python 3.8+ from this skill
folder. It uses the standard library. Both examples are synthetic.

```sh
python scripts/allowance.py assets/allowance-pass.csv
python scripts/allowance.py assets/allowance-fail.csv
```

Copy the header from the [passing example](assets/allowance-pass.csv). Use
UTF-8 and one row per feature and operation. All lengths are in millimetres.
Use unsigned decimal notation with at most 12 digits on each side of the
decimal point.

| Column | Meaning |
| --- | --- |
| `feature` | Unique printable identifier beginning with a letter or digit |
| `kind` | `od` for an external diameter or `bore` for an existing internal diameter |
| `stock_min_mm`, `stock_max_mm` | Positive incoming **diameter** limits |
| `final_min_mm`, `final_max_mm` | Positive outgoing **diameter** limits |
| `offset_max_mm` | Bound on relative centre displacement, measured radially |
| `required_mm` | Required removal per side, supplied by the process planner |

Use circular sections with parallel axes and independently bounded limits.
Use zero offset only if concentricity is an explicit assumption. An indicator
reading can include form error. Establish a defensible displacement bound
before entering it. Treat taper, distortion and other deviations outside
these envelopes separately.

| Kind | Minimum available per side |
| --- | --- |
| `od` | `(stock_min - final_max) / 2 - offset_max` |
| `bore` | `(final_min - stock_max) / 2 - offset_max` |

The output CSV gives the minimum, requirement and signed margin. Equality
passes. A negative minimum means that the final profile may extend beyond
available material. A negative margin means the specified removal cannot be
guaranteed. Exit 0 means every row passes, 1 means at least one shortfall,
and 2 means invalid input with no result rows.

In the [counterexample](assets/allowance-fail.csv), B1 has a midpoint stock
diameter of 33.00. At the lower limit only `(32.60 - 32.00) / 2 - 0.05 =
0.25 mm` remains. The 0.30 mm requirement is missed by 0.05 mm.
