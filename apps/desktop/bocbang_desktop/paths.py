"""Where things live, both from source and from the installed app."""

import os
import sys
from pathlib import Path


def data_dir() -> Path:
    override = os.environ.get("BOCBANG_DATA_DIR")
    if override:
        return Path(override)
    return Path(os.environ["LOCALAPPDATA"]) / "BocBang"


def web_dir() -> Path:
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        return Path(bundle) / "web"
    return Path(__file__).parents[2] / "web" / "dist"
