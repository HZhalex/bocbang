"""Uses a built BocBang.exe the way a person would, from first start to closing the window.

Usage: uv run python tools/check_package.py [BocBang.exe] [--model FILE.gguf]

Without --model the app downloads its own (1.4 GB), as it does on a first start.
"""

import argparse
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import zipfile
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RECORDING = ROOT / "packages" / "adapters" / "tests" / "fixtures" / "librispeech.flac"
START_SECONDS = 60
# On a first start this includes the download.
FINISH_SECONDS = 1500
CLOSE_SECONDS = 20


class App:
    """The running program, reached over the same local address its own window uses."""

    def __init__(self, exe: Path, data: Path) -> None:
        self._started = time.monotonic()
        self._exe = exe
        # With an empty data folder the app behaves as if it was never opened before.
        self._environment = {**os.environ, "BOCBANG_DATA_DIR": str(data)}
        self.process = subprocess.Popen([exe], env=self._environment)
        self._log = data / "logs" / "bocbang.log"
        self._address = self._wait_for_address()

    def _wait_for_address(self) -> str:
        while time.monotonic() - self._started < START_SECONDS:
            if self.process.poll() is not None:
                sys.exit(f"the app closed by itself with code {self.process.returncode}")
            text = self._log.read_text(encoding="utf-8") if self._log.exists() else ""
            if found := re.search(r"serving at (http://\S+)", text):
                print(f"window opening after {time.monotonic() - self._started:.1f} s")
                return found[1]
            time.sleep(0.2)
        sys.exit(f"the app did not start in {START_SECONDS} s")

    def get(self, path: str) -> bytes:
        return self._send(urllib.request.Request(self._address + path))  # noqa: S310

    def state(self) -> Any:
        return json.loads(self.get("api/state"))

    def add(self, name: str, content: bytes) -> None:
        address = f"{self._address}api/jobs?name={urllib.parse.quote(name)}"
        request = urllib.request.Request(address, content, {"X-BocBang": "1"})  # noqa: S310
        self._send(request)

    def _send(self, request: urllib.request.Request) -> bytes:
        with urllib.request.urlopen(request, timeout=60) as response:  # noqa: S310
            return bytes(response.read())

    def open_again(self) -> None:
        """The second copy shows the open window and ends. A message would wait for a click."""
        subprocess.run([self._exe], env=self._environment, check=True, timeout=CLOSE_SECONDS)
        assert self.process.poll() is None, "the first copy closed"
        print("opening it twice shows the same window")

    def close(self) -> None:
        """Without /F, taskkill clicks the window's close button. It fails if there is none."""
        taskkill = shutil.which("taskkill") or "taskkill"
        subprocess.run([taskkill, "/PID", str(self.process.pid)], check=True, capture_output=True)
        code = self.process.wait(CLOSE_SECONDS)
        assert code == 0, f"closed with code {code}"


def use(app: App) -> None:
    page = app.get("").decode()
    script = re.search(r'src="/(assets/[^"]+\.js)"', page)
    assert "<title>Bóc Băng</title>" in page, page
    assert script, page
    assert app.get(script[1])

    app.add("Đoạn mẫu.flac", RECORDING.read_bytes())
    app.add("hỏng.mp3", b"this is not audio")
    good, broken = wait_until_done(app)["jobs"]
    assert (good["status"], good["failure"]) == ("done", None), good
    assert (broken["status"], broken["failure"]) == ("failed", "unreadable_audio"), broken

    paragraphs = json.loads(app.get(f"api/jobs/{good['id']}/text"))
    heard = words(" ".join(paragraph["text"] for paragraph in paragraphs))
    said = words(RECORDING.with_suffix(".txt").read_text(encoding="utf-8"))
    same = SequenceMatcher(None, said, heard, autojunk=False).ratio()
    print(f"{same:.1%} of the words match, {app.state()['speed']:.1f} times faster than real time")
    # Not a measure of accuracy: the reference text writes "mister" where the model writes "Mr."
    assert same > 0.9, heard

    signs = {"txt": heard[0].encode(), "srt": b" --> ", "docx": b"word/document.xml"}
    for kind, sign in signs.items():
        with zipfile.ZipFile(io.BytesIO(app.get(f"api/export?format={kind}"))) as archive:
            assert archive.namelist() == [f"Đoạn mẫu.{kind}"]
            assert sign in archive.read(f"Đoạn mẫu.{kind}").lower(), kind
    print("txt, srt and docx exports are fine")


def wait_until_done(app: App) -> Any:
    deadline = time.monotonic() + FINISH_SECONDS
    shown = ""
    while time.monotonic() < deadline:
        state = app.state()
        model = state["model"]
        if model["phase"] == "failed":
            sys.exit(f"the model did not download: {model['failure']}")
        line = f"model {model['phase']} {model['receivedBytes'] / model['totalBytes']:.0%}"
        if line != shown and (shown := line):
            print(line)
        if all(job["status"] in ("done", "failed") for job in state["jobs"]):
            return state
        time.sleep(1)
    sys.exit(f"not finished after {FINISH_SECONDS} s")


def words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    default = ROOT / "dist" / "BocBang" / "BocBang.exe"
    parser.add_argument("exe", type=Path, nargs="?", default=default)
    parser.add_argument("--model", type=Path)
    wanted = parser.parse_args()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # Like the profile of someone whose Windows name has accents. Not every library copes.
        data = Path(folder) / "Nguyễn Văn Ánh"
        if wanted.model:
            (data / "models").mkdir(parents=True)
            shutil.copy(wanted.model, data / "models" / wanted.model.name)
        app = App(wanted.exe, data)
        try:
            use(app)
            app.open_again()
            app.close()
        finally:
            app.process.kill()
    print("the packaged app works")


if __name__ == "__main__":
    main()
