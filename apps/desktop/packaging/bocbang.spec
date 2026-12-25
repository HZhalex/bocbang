# PyInstaller recipe. tools/package.py builds the web pages first, then runs this.
import tomllib
from pathlib import Path

from PyInstaller.utils.hooks import collect_all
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
VERSION = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]

datas = [(str(ROOT / "apps/web/dist"), "web"), (str(ROOT / "LICENSE"), "."), (str(ROOT / "NOTICE"), ".")]
binaries, hiddenimports = [], []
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
