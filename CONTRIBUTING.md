# Contributing

Start with a small drawing that demonstrates one issue. A reproducible missed overlap or a false alarm is especially useful. Include the DimSift version, operating system, PDF exporter, page, DPI, expected reading, observed reading and a short explanation of what the letter or line belongs to.

Never attach a customer's print, a proprietary template, a license key, a production model or an unredacted report. A synthetic PDF made with the test helpers is preferable. Check metadata, embedded objects, layers, file names and title blocks. Only share material you have permission to distribute.

## Local checks

In a fresh virtual environment, from the project root, run

```sh
python -m pip install -e ".[dev]"
python -m unittest discover -s tests -v
```

Add a regression test showing the issue before changing the detector. Keep millimetre coordinates separate from model dimensions. For viewer changes, open `demo.html` and check both languages, all four marks, fit, the revised sheet and a narrow window. Keep it functional from a local file with networking disabled.

## Example and packaging

- [STEP comparison and model rebuild](docs/geometry.md) uses Open CASCADE. With the same dependency installed, `python tools/build_viewer.py` regenerates the WebGL preview from the STEP.
- `python tools/build_cards.py` regenerates the blank training forms from `examples/flange/workshop.json`. Render the two pages at 1.9× using `python tools/render_cards.py`. Check that all fields remain blank.
- For DS-002 through DS-004, run `python tools/build_models.py --check` to check the existing STEP solids, `python tools/build_viewer.py --all` for all previews and `python tools/build_case_cards.py` for the new blank forms and thumbnails. Run `python tools/verify_cases.py --self-test` to compare the six additional plots and exercise deliberately altered outlines.
- ZWCAD Mechanical produced the reference PDFs separately. Preserve them for the comparison tests. To reproduce the reports, run the two commands in the README, replacing the output names with the matching sample paths. Use `--force` only when deliberately updating those fixtures.
- Build a standard wheel with `python -m pip wheel . --no-deps -w dist`. The [offline Windows builder](tools/build_windows.py) lists the pinned dependency wheels and packaging commands. Verify on an extracted copy. The builder does not publish files.

DimSift contributions are distributed under [Apache-2.0](LICENSE). Third-party libraries, embedded fonts and product marks retain their respective terms. The offline bundle carries dependency license texts alongside their original wheels.
