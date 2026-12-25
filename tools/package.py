"""Builds the Windows app: the web pages, then dist/BocBang/BocBang.exe, then the installer.

Usage: uv run python tools/package.py [--installer]
"""

import argparse
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
PACKAGING = ROOT / "apps" / "desktop" / "packaging"


def app_version() -> str:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return str(project["project"]["version"])


def build_app() -> None:
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("Node.js is missing: https://nodejs.org")
    if not (WEB / "node_modules").is_dir():
        _run(npm, "ci", folder=WEB)
    _run(npm, "run", "build", folder=WEB)
    pyinstaller = (sys.executable, "-m", "PyInstaller", "--noconfirm")
    folders = ("--distpath", ROOT / "dist", "--workpath", ROOT / "build")
    _run(*pyinstaller, *folders, PACKAGING / "bocbang.spec")
    for name in ("LICENSE", "NOTICE"):  # Next to the .exe, where people can find them.
        shutil.copy(ROOT / name, ROOT / "dist" / "BocBang" / f"{name}.txt")


def build_installer() -> Path:
    compiler = _find_inno_setup()
    if compiler is None:
        sys.exit("Inno Setup 6 is missing: winget install JRSoftware.InnoSetup, or set ISCC")
    version = app_version()
    _run(compiler, "/Q", f"/DVersion={version}", f"/DRoot={ROOT}", PACKAGING / "installer.iss")
    return ROOT / "dist" / f"BocBang-Setup-{version}.exe"


def _find_inno_setup() -> Path | None:
    chosen = os.environ.get("ISCC") or shutil.which("ISCC")
    if chosen:
        return Path(chosen)
    for base in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        parent = Path(os.environ.get(base, ""))
        for folder in (parent, parent / "Programs"):
            if (compiler := folder / "Inno Setup 6" / "ISCC.exe").is_file():
                return compiler
    return None


def _run(*command: str | Path, folder: Path = ROOT) -> None:
    subprocess.run([str(part) for part in command], cwd=folder, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installer", action="store_true", help="also build the installer")
    wanted = parser.parse_args()
    build_app()
    print("built", ROOT / "dist" / "BocBang" / "BocBang.exe")
    if wanted.installer:
        print("built", build_installer())


if __name__ == "__main__":
    main()
