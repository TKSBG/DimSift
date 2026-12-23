# Check the DS-001 flange geometry

The two drawings of the stepped flange hub were plotted in ZWCAD Mechanical.
[Revision A](../examples/flange/before.pdf) has three strokes crossing
dimension labels and one pair of overlapping hole notes.
[Revision B](../examples/flange/after.pdf) resolves these collisions.
Both PDFs should match the same [nominal STEP solid](../examples/flange/flange.step).

## Run the optional geometry check

From the repository root, in a Python 3.12 virtual environment, run

```sh
python -m pip install -e . "cadquery-ocp>=7.9,<7.10"
python tools/verify_flange.py
```

The [verifier](../tools/verify_flange.py) reads the three files in
`examples/flange` without modifying them. It exits with a nonzero status on
mismatch. The bundled example should produce this output.

```text
flange.step: one valid solid, 743753.211 mm^3
before.pdf: 21 end-view circles and 27 section spans match
after.pdf: 21 end-view circles and 27 section spans match
```

Ordinary DimSift PDF inspection runs without Open CASCADE. The optional
[STEP generator](../tools/build_flange.py) rebuilds only the solid and
checks the exported file. The CAD plots are supplied separately. To check
the regenerated solid against the published drawings, run

```sh
python tools/build_flange.py --step --out build/ds001
python tools/verify_flange.py --step build/ds001/flange.step
```

## What gets compared

The verifier reads the exported solid independently of the drawing paths.
It uses DimSift's full vector output, the known first-angle A3 layout at
1:1 scale and the measured 0.50 mm outline width. Coordinates below are in
millimetres from the lower-left paper corner.

| Check | Method |
| --- | --- |
| Solid | Read one STEP root and check solid count, shape validity and volume. |
| End view on the right | Group curved outlines by PDF path. Compare their centres and diameters relative to (303, 160) with the STEP circular rims projected along Z. Five concentric rims and eight pairs of bolt-hole rims give 21 distinct circles. |
| Section B-B on the left | Retain the half with X ≤ 0 and use Open CASCADE hidden-line removal looking from +X. On paper, right is −Z and up is +Y relative to (169, 160). Include the visible edges behind the cut, such as the far edges of the counterbores. Merge touching or overlapping collinear intervals before comparing the 27 visible spans. |

For the nominal volume, add the three outer cylinders and subtract the
stepped bore and eight counterbored holes. Each term uses diameter squared
times axial length.

```text
V = (π / 4) × (180² × 22 + 96² × 46 + 80² × 16
               − 52² × 72 − 64² × 12
               − 8 × (14² × 16 + 22² × 6))
  = 236744π mm³
```

The verifier rounds centres, diameters and span coordinates to 0.01 mm.
It allows 0.003 mm for arc joins, closure and the difference between
horizontal and vertical diameters. PDF cubic arcs approximate circles.
The largest sampled radial deviation on the bundled plots was about
0.0248 mm on the 180 mm rim. The verifier allows 0.03 mm for this effect.
These values describe the file comparison only.

## Scope

The script relies on DS-001's fixed view locations, axial features and
line weights. It does not infer views from arbitrary drawings, interpret
dimension text, validate tolerances, examine surface finish or approve
parts for manufacture. Use regular DimSift PDF inspection to find the
annotation collisions.
