"""Check minimum radial machining allowance for concentric envelopes or planar faces."""

import argparse
import csv
import re
import sys
from decimal import Decimal
from pathlib import Path

HEADER = (
    "feature", "kind", "stock_min_mm", "stock_max_mm",
    "final_min_mm", "final_max_mm", "offset_max_mm", "required_mm",
)
OUTPUT = ("feature", "kind", "minimum_mm", "required_mm", "margin_mm", "result")


def number(field, value):
    # These bounds keep the two subtractions and halving exact at 28 digits.
    if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,12})?", value):
        raise ValueError(f"{field} requires a nonnegative decimal in mm")
    return Decimal(value)


def display(value):
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def check(row):
    if len(row) != len(HEADER):
        raise ValueError(f"expected {len(HEADER)} columns, got {len(row)}")
    feature, kind, *values = (item.strip() for item in row)
    if not feature or not feature[0].isalnum() or not feature.isprintable():
        raise ValueError("feature must be printable and start with a letter or digit")
    if kind not in ("od", "bore", "face+", "face-"):
        raise ValueError("kind must be od, bore, face+ or face-")

    s_min, s_max, f_min, f_max, offset, required = (
        number(field, value) for field, value in zip(HEADER[2:], values)
    )
    if kind in ("od", "bore") and min(s_min, f_min) <= 0:
        raise ValueError("diameters must be positive")
    if s_min > s_max or f_min > f_max:
        raise ValueError("lower limit exceeds upper limit")

    # The smallest outside stock or largest existing bore limits cleanup.
    difference = s_min - f_max if kind in ("od", "face+") else f_min - s_max
    minimum = difference / (2 if kind in ("od", "bore") else 1) - offset
    margin = minimum - required
    return (
        feature, kind, display(minimum), display(required), display(margin),
        "PASS" if margin >= 0 else "FAIL",
    )


def evaluate(source):
    reader = csv.reader(source, strict=True)
    if tuple(next(reader, ())) != HEADER:
        raise ValueError("expected header " + ",".join(HEADER))
    seen = set()
    results = []
    for row in reader:
        if not row:
            continue
        try:
            result = check(row)
            if result[0] in seen:
                raise ValueError(f"duplicate feature {result[0]!r}")
        except ValueError as exc:
            raise ValueError(f"line {reader.line_num}: {exc}") from exc
        seen.add(result[0])
        results.append(result)
    if not results:
        raise ValueError("no feature rows")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, help="UTF-8 CSV with dimensions in mm")
    args = parser.parse_args()
    try:
        with args.csv_path.open(encoding="utf-8-sig", newline="") as source:
            results = evaluate(source)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))

    # Emit only after validating the complete file.
    sys.stdout.reconfigure(encoding="utf-8", newline="")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(OUTPUT)
    writer.writerows(results)
    return int(any(row[-1] == "FAIL" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
