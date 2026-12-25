# PyInstaller recipe. tools/package.py builds the web pages first, then runs this.
import sys
import tomllib
from pathlib import Path

from av._core import library_meta
from PyInstaller.utils.hooks import collect_all, copy_metadata
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo,
    StringFileInfo,
    StringStruct,
    StringTable,
    VarFileInfo,
    VarStruct,
    VSVersionInfo,
)

ROOT = Path(SPECPATH).parents[2]
LICENSES = ROOT / "third_party/licenses"
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]

# The PyAV on PyPI has GPL parts, which would put the whole installer under the GPL: docs/adr/0007.
if {part["license"] for part in library_meta.values()} != {"LGPL version 2.1 or later"}:
    raise SystemExit("PyAV carries an FFmpeg that is not under LGPL 2.1. Run: uv sync")

datas = [
    (str(ROOT / "apps/web/dist"), "web"),
    (str(LICENSES / "*.txt"), "licenses"),
    (str(Path(sys.base_prefix) / "LICENSE.txt"), "licenses/python"),
]
binaries, hiddenimports = [], []

# Every library brings its license text along with its metadata, or has it in third_party/licenses.
for folder, name in copy_metadata("bocbang-desktop", recursive=True):
    library = name.split("-")[0]
    if library.startswith("bocbang"):
        continue
    if not any(Path(folder).rglob("*LICENSE*")) and not (LICENSES / f"{library}.txt").is_file():
        raise SystemExit(f"{library} has no license text. Add {LICENSES / library}.txt")
    datas.append((folder, name))

# transcribe-cpp finds its libraries at run time, so PyInstaller cannot see them by itself.
for package in ("transcribe_cpp", "transcribe_cpp_native"):
    more_datas, more_binaries, more_imports = collect_all(package)
    datas += more_datas
    binaries += more_binaries
    hiddenimports += more_imports

analysis = Analysis(
    [str(ROOT / "apps/desktop/bocbang_desktop/__main__.py")],
    datas=datas,
    binaries=binaries,
    hiddenimports=hiddenimports,
    # Tools for developers that some libraries mention but the app never uses.
    excludes=["bocbang_core.testing", "mypy", "pygments", "pytest", "rich", "setuptools", "tkinter"],
)


def needed(entry):
    # The app runs on the CPU only (docs/adr/0003); the graphics library alone is 43 MB.
    return "ggml-vulkan" not in entry[0]


analysis.binaries = [entry for entry in analysis.binaries if needed(entry)]
analysis.datas = [entry for entry in analysis.datas if needed(entry)]

# What Windows shows in Task Manager and under Properties > Details.
numbers = (*(int(part) for part in VERSION.split(".")), 0)
about = {
    "CompanyName": "HZhalex",
    "FileDescription": "Bóc Băng",
    "FileVersion": VERSION,
    "LegalCopyright": "Copyright 2026 HZhalex. Apache License 2.0",
    "ProductName": "Bóc Băng",
    "ProductVersion": VERSION,
}
details = VSVersionInfo(
    ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
    kids=[
        # 042A is Vietnamese, 04B0 is Unicode.
        StringFileInfo([StringTable("042A04B0", [StringStruct(*pair) for pair in about.items()])]),
        VarFileInfo([VarStruct("Translation", [0x042A, 0x04B0])]),
    ],
)

exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="BocBang",
    icon=str(Path(SPECPATH) / "bocbang.ico"),
    version=details,
    console=False,
)
# One folder, not one file: it starts faster, and the LGPL needs FFmpeg's DLLs to be replaceable.
COLLECT(exe, analysis.binaries, analysis.datas, name="BocBang")
