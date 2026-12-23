"""Render the two unfilled training card thumbnails for the offline demo."""
from pathlib import Path
from contextlib import closing

import pypdfium2 as pdf


def main():
    base = Path(__file__).resolve().parents[1] / "examples" / "flange"
    with closing(pdf.PdfDocument(base / "workshop.pdf")) as doc:
        if len(doc) != 2:
            raise ValueError("Expected two blank workshop cards.")
        for index in range(2):
            with closing(doc[index]) as page, closing(page.render(scale=1.9)) as bitmap:
                bitmap.to_pil().save(base / f"card{index + 1}.png", optimize=True)


if __name__ == "__main__":
    main()
