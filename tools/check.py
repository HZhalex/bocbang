"""Runs every check that GitHub runs, several at a time, and prints only what failed.

Usage: uv run python tools/check.py
"""

import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "apps" / "web"
TESTS = ("packages/*/tests", "apps/*/tests", "tools/tests")
AT_ONCE = 5

type Check = tuple[str, list[str], Path]


def checks() -> list[Check]:
    python = [sys.executable, "-m"]
    lint_imports = shutil.which("lint-imports", path=str(Path(sys.executable).parent))
    npm = _npm()
    return [
        # The browser tests take longest, so they start first.
        ("web in the browser", [npm, "run", "e2e"], WEB),
        # Each file runs by itself, so a slow one does not hold up the others.
        *((file, [*python, "pytest", file], ROOT) for file in test_files()),
        ("web units", [npm, "test"], WEB),
        ("types", [*python, "mypy", "packages", "apps", "tools"], ROOT),
        ("style", [*python, "ruff", "check", "."], ROOT),
        ("format", [*python, "ruff", "format", "--check", "."], ROOT),
        ("layers", [lint_imports or "lint-imports"], ROOT),
        ("readmes", [sys.executable, "tools/check_readmes.py"], ROOT),
    ]


def test_files() -> list[str]:
    found = [file for folder in TESTS for file in ROOT.glob(f"{folder}/**/test_*.py")]
    return sorted(file.relative_to(ROOT).as_posix() for file in found)


def run(check: Check) -> tuple[bool, str]:
    name, command, folder = check
    started = time.monotonic()
    # The browser tests start their own server and must use this same Python.
    environment = {**os.environ, "BOCBANG_PYTHON": sys.executable, "PYTHONUTF8": "1"}
    result = subprocess.run(
        command, cwd=folder, env=environment, capture_output=True, encoding="utf-8", check=False
    )
    passed = result.returncode == 0
    line = f"{'ok  ' if passed else 'FAIL'}  {name}  ({time.monotonic() - started:.0f} s)"
    return passed, line if passed else f"{line}\n{result.stdout}{result.stderr}"


def _npm() -> str:
    return shutil.which("npm") or sys.exit("Node.js is missing: https://nodejs.org")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    # Includes the type check. The browser tests need the fresh pages, so this cannot wait.
    passed, text = run(("web build", [_npm(), "run", "build"], WEB))
    print(text, flush=True)
    if passed:
        with ThreadPoolExecutor(AT_ONCE) as pool:
            for done in as_completed([pool.submit(run, check) for check in checks()]):
                ok, text = done.result()
                print(text, flush=True)
                passed = passed and ok
    sys.exit(0 if passed else 1)


if __name__ == "__main__":
    main()
