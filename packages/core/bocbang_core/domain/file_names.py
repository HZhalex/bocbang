"""Names that come from the user and names that go back to them."""

import unicodedata
from collections.abc import Iterable
from pathlib import PurePath, PureWindowsPath

MAX_LENGTH = 180
FALLBACK = "audio"
_FORBIDDEN_ON_WINDOWS = '<>:"/\\|?*'


def clean_file_name(raw: str) -> str:
    """Keep only the last path part, without characters Windows refuses in a file name.

    Files that come from a Mac spell "ề" as three characters; NFC makes it the one Windows uses.
    """
    name = PureWindowsPath(unicodedata.normalize("NFC", raw)).name
    name = "".join(
        char for char in name if char.isprintable() and char not in _FORBIDDEN_ON_WINDOWS
    )
    name = name.strip(" .")
    if len(name) > MAX_LENGTH:
        suffix = PurePath(name).suffix[:10]
        name = name[: MAX_LENGTH - len(suffix)] + suffix
    return name or FALLBACK


def unique_names(names: Iterable[str]) -> list[str]:
    """Number repeats so files in one folder or zip never overwrite each other.

    Windows treats ``A.txt`` and ``a.txt`` as the same file, so the comparison ignores case.
    """
    taken: set[str] = set()
    result: list[str] = []
    for name in names:
        path = PurePath(name)
        candidate, number = name, 2
        while candidate.lower() in taken:
            candidate = f"{path.stem} ({number}){path.suffix}"
            number += 1
        taken.add(candidate.lower())
        result.append(candidate)
    return result
