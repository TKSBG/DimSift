"""Windows drag-and-drop launcher. One new results folder per review."""
import argparse
from datetime import datetime
import os
from pathlib import Path
import sys
import tempfile

from dimsift.cli import main as inspect_cli


ROOT = Path(__file__).resolve().parent


def review():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quiet", action="store_true")
    parser.add_argument("pdf", nargs="?", type=Path,
                        default=ROOT / "examples" / "flange" / "before.pdf")
    args = parser.parse_args()
    pdf = args.pdf.resolve(strict=True)
    if not pdf.is_file() or pdf.suffix.lower() != ".pdf":
        raise ValueError("Choose one PDF file.")
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    prefix = datetime.now().strftime("%Y%m%d-%H%M%S-")
    folder = Path(tempfile.mkdtemp(dir=reports, prefix=prefix))
    html = folder / "report.html"
    data = folder / "report.json"
    code = inspect_cli(["inspect", str(pdf), "--lang", "zh",
                        "--html", str(html), "--json", str(data)])
    if code == 2:
        if not any(folder.iterdir()):
            folder.rmdir()
        return code
    print(f"HTML: {html}\nJSON: {data}")
    if not args.quiet:
        try:
            os.startfile(str(html))
        except OSError:
            print("Open the HTML report manually.", file=sys.stderr)
    return code


if __name__ == "__main__":
    try:
        raise SystemExit(review())
    except (OSError, ValueError) as exc:
        print(f"DimSift: {exc}", file=sys.stderr)
        raise SystemExit(2)
