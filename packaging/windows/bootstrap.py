"""Install only the bundled wheels, locally, into an isolated venv."""
import os
from pathlib import Path
import subprocess
import sys
import sysconfig


ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".venv"
OWNER = ENV / ".dimsift"


def run(python, *args):
    subprocess.run([str(python), "-I", "-B", "-X", "utf8", *args], check=True, cwd=ROOT)


def install():
    if (sys.implementation.name != "cpython" or sys.version_info[:2] != (3, 12)
            or sysconfig.get_platform() != "win-amd64"):
        raise ValueError("This package needs 64-bit x86 CPython 3.12 for Windows.")
    # Never activate the venv or alter user configuration.
    os.environ["PIP_CONFIG_FILE"] = os.devnull
    if ENV.exists():
        if ENV.is_symlink() or ENV.is_junction() or not OWNER.is_file():
            raise ValueError("Unrelated .venv found. Extract the ZIP in an empty folder.")
    else:
        ENV.mkdir()
        OWNER.touch(exist_ok=False)
    run(sys.executable, "-m", "venv", str(ENV))
    python = ENV / "Scripts" / "python.exe"
    run(python, "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-input",
        "install", "--no-index", "--no-cache-dir", "--only-binary=:all:", "--no-deps",
        "--force-reinstall", "--require-hashes", "--find-links", "wheels",
        "-r", "requirements-offline.txt")
    run(python, "-m", "pip", "--isolated", "--disable-pip-version-check", "check")
    run(python, "-c", "from dimsift.cli import main; main(['--version'])")


if __name__ == "__main__":
    try:
        install()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"DimSift: {exc}", file=sys.stderr)
        raise SystemExit(2)
