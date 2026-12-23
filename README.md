# DimSift

**Catch lines through dimensions and overlapping notes in CAD PDFs.** Run one local command, open the annotated sheet in your browser and click any finding to see the original lettering.

[简体中文](README.zh-CN.md) · [Try the drawings](#spot-the-four-edits) · [Check the STEP geometry](docs/geometry.md) · [Agent skills](#three-review-skills)

![DimSift inspecting four ZWCAD Mechanical drawings and their revisions](docs/assets/dimsift.gif)

## Four parts, four reading challenges

Open [demo.html](demo.html) locally from the extracted source ZIP. Switch parts without losing the current view. Each case includes a rotatable model, two ZWCAD Mechanical plots and blank process and inspection forms.

| Part | What would you check? | A → B findings |
|---|---|---|
| [DS-001 · Flange sleeve](examples/flange/after.pdf) | Does bolt-circle diameter control hole position? | 4 → 0 |
| [DS-002 · Hollow spindle](examples/spindle/after.pdf) | Which groove wall sits 35 mm from the end? | 4 → 0 |
| [DS-003 · Fixture plate](examples/plate/after.pdf) | How does a 30 mm pitch give a 46 mm slot? | 3 → 0 |
| [DS-004 · Twin-bore link](examples/link/after.pdf) | Which bore gets the larger counterbore? | 4 → 0 |

[Independent readings, models and cards](docs/case-review.md) · [Verify the three additional parts](docs/case-geometry.md). Counts refer to PDF object pairs. One stroke can affect several objects.

## Spot the four edits

Can you read every callout on [this A3 sheet](examples/flange/before.pdf)? The two revisions of this teaching part share the same [STEP solid](examples/flange/flange.step). Both were plotted in ZWCAD Mechanical using a first-angle section and end view.

**No setup for the demo.** Extract the source ZIP and open [demo.html](demo.html) locally in a browser. Rotate the model, compare the marked sheets and open the [fillable process & inspection cards](examples/flange/workshop.pdf). The PDF drawing is in Chinese. The report switches between English and Chinese. WebGL 2 is needed only for the model.

<details>
<summary>Show the locations and compare revisions</summary>

| Sheet | Line on text | Text on text | Result |
|---|---|---|---|
| [A · seeded faults](examples/flange/before.pdf) | 22±0.05, Ø146±0.05, Ø52H7 | Through-hole and counterbore notes | [4 findings](examples/flange/before.json) |
| [B · redrafted](examples/flange/after.pdf) | 0 | 0 | [0 findings](examples/flange/after.json) |

The optional [geometry check](docs/geometry.md) compares 21 end-view circles and 27 section spans on **each** plot against the solid. It is specific to this example. See the [independent reading](docs/blind-review.md) for checks that numbers alone cannot resolve.
</details>

## Check a drawing

The Windows x64 offline ZIP requires CPython 3.12. Extract it, run `install.cmd` and drop a PDF on `review.cmd`.

For a source installation, use Python 3.10+ in a virtual environment. From the extracted project directory run

```sh
python -m pip install .
dimsift inspect examples/flange/before.pdf --html review.html --json review.json
```

Open `review.html` in a browser. The first command to inspect the sample deliberately returns **1**. Now check the revised sheet.

```sh
dimsift inspect examples/flange/after.pdf --html revised.html --json revised.json
```

Replace the input path with your own vector PDF. Use `python -m dimsift` if the console script isn't on PATH. Both output files are optional. Use new names or explicitly pass `--force` to replace existing reports. Use `--lang zh` for a Chinese viewer.

| Exit | Meaning |
|---:|---|
| 0 | No confirmed ink overlaps in the inspected content |
| 1 | Inspect one or more marked locations |
| 2 | Invalid input, invocation or output error |
| 3 | Incomplete coverage. Check the warnings even when hits were found |

## What counts as a collision?

DimSift reads vector strokes and text objects with PDFium, identifies geometrically plausible intersections and compares their rendered ink in small crops. The default comparison is 480 dpi. Change it with `--dpi` (180–1600). The JSON includes the input hash, page, candidate text and positions in **paper millimetres from the lower left**. Near misses are kept separate. The standalone HTML embeds sheet previews.

- Export searchable text and stroked linework. Scans, rotated pages, outlined text, fill-only paths, annotations, form fields, clipping, white masks, transparency, very light colours and unusual font encodings can reduce coverage. Mixed outlined and live text can be hard to identify. Review the original PDF.
- Some intentional crossings will be flagged. Zero findings cannot establish dimension completeness, GD&T correctness, standards compliance or fitness for machining.
- Inspection runs locally without a CAD license, cloud service or AI model. Treat reports as sensitive copies of your drawing. Only open trusted files. The optional agent workflows follow the data policy of your own agent host.

## Three review skills

Copy selected folders under [skills](skills) into your agent's skills directory, such as `~/.codex/skills/`. Keep the assets and scripts together. Check for a same-name folder before copying. Start a new session in an environment where the CLI is available.

| Skill | Task |
|---|---|
| [drawing-review](skills/drawing-review/SKILL.md) | Inspect the plot and verify whether each mark actually obscures text. Compare revisions. |
| [blind-drawing-review](skills/blind-drawing-review/SKILL.md) | Give a fresh reader only the drawing. Compare their reconstruction with the intended features afterwards. |
| [machining-review](skills/machining-review/SKILL.md) | Trace datums, operations and inspection needs. Run the supplied worst-case stock allowance examples. |

This release contains the PDF checker, skills and teaching examples. CAD automation, DWG editing and a general STEP-to-drawing converter are outside its scope. **Training material only. Do not manufacture from the supplied files.**

[Contributing & tests](CONTRIBUTING.md) · [Apache-2.0](LICENSE) · Independent project, unaffiliated with ZWSOFT.
