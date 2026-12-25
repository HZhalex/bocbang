"""Checks that every folder explains itself and that no link in the documents is dead.

A folder needs a README.md that names everything next to it, so a new file cannot be added
without a word about what it is for.

Usage: uv run python tools/check_readmes.py
"""

import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
# GitHub would show .github/README.md in place of the project's own. The skill is third-party.
SKIPPED = ("/.github", "/.claude/skills/frontend-design")
NEEDS_NO_MENTION = {"README.md", "__init__.py", "py.typed"}
LINK = re.compile(r"\]\(([^)#\s]+)")
README = "README.md"


def problems(files: Iterable[PurePosixPath], read: Callable[[PurePosixPath], str]) -> list[str]:
    known = set(files)
    contents: dict[PurePosixPath, set[str]] = {}
    for path in known:
        for child, folder in zip((path, *path.parents), path.parents, strict=False):
            contents.setdefault(folder, set()).add(child.name)
    found: list[str] = []
    for folder, names in sorted(contents.items()):
        if f"/{folder}" in SKIPPED:
            continue
        if folder / README not in known:
            found.append(f"{folder}: no {README}")
            continue
        text = read(folder / README)
        missing = sorted(name for name in names - NEEDS_NO_MENTION if name not in text)
        found += [f"{folder / README}: does not mention {name}" for name in missing]
    for page in sorted(path for path in known if path.suffix == ".md"):
        for target in LINK.findall(read(page)):
            if "://" in target or target.startswith("mailto:"):
                continue
            there = _tidy(page.parent / target)
            if there not in known and there not in contents:
                found.append(f"{page}: dead link {target}")
    return found


def _tidy(path: PurePosixPath) -> PurePosixPath:
    parts: list[str] = []
    for part in path.parts:
        if part == ".." and parts:
            parts.pop()
        elif part != ".":
            parts.append(part)
    return PurePosixPath(*parts)


def project_files() -> list[PurePosixPath]:
    """What Git tracks or would track, so build results and downloads do not count."""
    command = ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    listed = subprocess.run(command, cwd=ROOT, check=True, capture_output=True).stdout
    names = listed.decode("utf-8").split("\0")
    return [PurePosixPath(name) for name in names if name and (ROOT / name).is_file()]


def main() -> None:
    files = project_files()
    found = problems(files, lambda path: (ROOT / path).read_text(encoding="utf-8"))
    if found:
        sys.exit("\n".join(found))
    print(f"every folder explains itself ({len(files)} files)")


if __name__ == "__main__":
    main()
