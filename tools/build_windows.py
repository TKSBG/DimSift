"""Build the Windows x64 CPython 3.12 offline ZIP, using local wheels only.

From the project root, with a recent setuptools and pip on the build host:
    python -m pip wheel . --no-deps -w dist
    python -m pip download --dest wheels --only-binary=:all: --no-deps \
        --platform win_amd64 --python-version 312 --implementation cp --abi cp312 \
        Pillow==13.0.0 pypdfium2==5.16.0
    python tools/build_windows.py --dist dist --wheels wheels --out dist
"""
import argparse
import hashlib
from pathlib import Path
import re
import zipfile


ROOT = Path(__file__).resolve().parents[1]
WINDOWS = ROOT / "packaging" / "windows"
EXAMPLES = (
    "after.html", "after.pdf", "after.json", "before.html", "before.pdf", "before.json",
    "model.html", "flange.step", "workshop.pdf", "workshop.json", "card1.png", "card2.png",
)
SKILLS = (
    "blind-drawing-review", "drawing-review", "machining-review", "view-planning", "tolerance-review",
)
VERSION = re.search(r'^version = "([0-9.]+)"$', (ROOT / "pyproject.toml").read_text(
    encoding="utf-8"), re.MULTILINE).group(1)


def contents(dist, wheels):
    files = {}

    def copy(name, source):
        data = source.read_bytes()
        if source.suffix in (".cmd", ".txt"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        files[name] = data

    for fname in ("install.cmd", "review.cmd", "bootstrap.py", "review.py", "START.txt"):
        copy(fname, WINDOWS / fname)
    for fname in ("LICENSE", "AUTHORS.md", "CITATION.cff", "demo.html", "tolerance.html", "docs/tolerance.md"):
        copy(fname, ROOT / fname)
    for case in ("flange", "spindle", "plate", "link"):
        for fname in EXAMPLES:
            name = "examples/" + case + "/" + fname.replace("flange.step", case + ".step")
            copy(name, ROOT / name)
    for sample in sorted((ROOT / "examples" / "tolerance").glob("*.json")):
        copy(sample.relative_to(ROOT).as_posix(), sample)
    for skill in SKILLS:
        folder = ROOT / "skills" / skill
        if not all((folder / name).is_file() for name in ("SKILL.md", "LICENSE")):
            raise FileNotFoundError(f"Missing skill {skill}")
        for path in sorted(folder.rglob("*")):
            if path.is_file() and (path.name == "LICENSE" or path.suffix in (
                    ".py", ".md", ".csv", ".yaml", ".json")):
                copy(path.relative_to(ROOT).as_posix(), path)

    lock = []
    for wheel in (dist / f"dimsift-{VERSION}-py3-none-any.whl",
                  wheels / "pillow-13.0.0-cp312-cp312-win_amd64.whl",
                  wheels / "pypdfium2-5.16.0-py3-none-win_amd64.whl"):
        pkg, version, *_ = wheel.name.split("-")
        data = wheel.read_bytes()
        files["wheels/" + wheel.name] = data
        lock.append(f"{pkg}=={version} --hash=sha256:{hashlib.sha256(data).hexdigest()}")
        with zipfile.ZipFile(wheel) as source:
            if source.testzip():
                raise ValueError(f"Corrupt wheel {wheel.name}")
            prefix = f"{pkg}-{version}.dist-info/licenses/"
            names = [n for n in source.namelist() if n.startswith(prefix) and not n.endswith("/")]
            if not names:
                raise ValueError(f"Missing licenses in {wheel.name}")
            if pkg != "dimsift":
                for name in names:
                    files[f"third-party/{pkg}/" + name[len(prefix):]] = source.read(name)
    files["requirements-offline.txt"] = ("\n".join(lock) + "\n").encode("ascii")
    return files


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--dist", type=Path, default=Path("dist"))
    cli.add_argument("--wheels", type=Path, default=Path("wheels"))
    cli.add_argument("--out", type=Path, default=Path("dist"), help="Output directory")
    args = cli.parse_args()
    files = contents(args.dist, args.wheels)
    args.out.mkdir(parents=True, exist_ok=True)
    name = f"DimSift-{VERSION}-Win64-Python312"
    output = args.out / (name + ".zip")
    with zipfile.ZipFile(output, "x") as archive:
        for rel, data in sorted(files.items()):
            parts = rel.split("/")
            if any(x in ("", ".", "..") or "\\" in x or ":" in x for x in parts):
                raise ValueError(f"Unexpected path {rel}")
            info = zipfile.ZipInfo(name + "/" + rel)
            info.create_system = 0
            info.external_attr = 0x20
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(output) as archive:
        if archive.testzip() or len(archive.namelist()) != len(files):
            raise ValueError("ZIP verification failed")
    print(output)
    print(f"{len(files)} files, {output.stat().st_size} bytes")
    print("SHA256", hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
