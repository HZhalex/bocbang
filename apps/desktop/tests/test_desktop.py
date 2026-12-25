import ctypes
import re
import subprocess
import sys
import urllib.request
import zipfile
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from fastapi import FastAPI

from bocbang_adapters.export.exporters import TxtExporter, ZipArchiver
from bocbang_core.application.export_transcripts import ExportTranscripts
from bocbang_core.application.ports import ExportFormat
from bocbang_core.testing.fakes import MemoryJobs
from bocbang_core.testing.job_repository_contract import NOW, SEGMENT, make_job
from bocbang_desktop import paths
from bocbang_desktop.closing import may_close
from bocbang_desktop.local_server import LocalServer
from bocbang_desktop.save import PageApi
from bocbang_desktop.windows import (
    AlreadyOpen,
    SingleInstance,
    announce_open,
    keep_awake,
    shutting_down,
)

HOLD_LOCK = """
import sys
from pathlib import Path
from bocbang_desktop.windows import SingleInstance
with SingleInstance(Path(sys.argv[1])):
    print("locked", flush=True)
    sys.stdin.read()
"""


def test_server_answers_only_on_this_machine() -> None:
    app = FastAPI()
    app.get("/ping")(lambda: "pong")
    with LocalServer(app) as server:
        assert server.url.startswith("http://127.0.0.1:")
        with urllib.request.urlopen(f"{server.url}ping") as response:  # noqa: S310
            assert response.read() == b'"pong"'
    with pytest.raises(OSError, match="refused"):
        urllib.request.urlopen(f"{server.url}ping", timeout=5)  # noqa: S310


def test_server_that_cannot_start_says_so() -> None:
    @asynccontextmanager
    async def broken(app: FastAPI) -> AsyncIterator[None]:
        raise OSError("disk unplugged")
        yield

    with pytest.raises(RuntimeError, match="did not start"), LocalServer(FastAPI(lifespan=broken)):
        pass


def test_second_copy_is_refused_until_the_first_ends(tmp_path: Path) -> None:
    lock = tmp_path / "new" / "app.lock"
    first = subprocess.Popen(  # noqa: S603
        [sys.executable, "-c", HOLD_LOCK, str(lock)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    )
    assert first.stdout is not None
    assert first.stdout.readline().strip() == "locked"
    with pytest.raises(AlreadyOpen), SingleInstance(lock):
        pass
    # Killed, as in a crash: the lock must not stay behind.
    first.kill()
    first.communicate()
    with SingleInstance(lock):
        pass


def test_installer_sees_that_the_app_is_open() -> None:
    recipe = Path(__file__).parents[1] / "packaging" / "installer.iss"
    name = re.search("^AppMutex=(.+)$", recipe.read_text(encoding="utf-8"), re.MULTILINE)
    assert name
    announce_open()
    synchronize = 0x100000
    assert ctypes.windll.kernel32.OpenMutexW(synchronize, False, name[1])


def test_windows_stays_awake_only_while_asked() -> None:
    required, continuous = 0x1, 0x80000000
    # Each call answers with the state before it.
    swap_state = ctypes.windll.kernel32.SetThreadExecutionState
    with keep_awake():
        assert swap_state(continuous | required) & required
    assert not swap_state(continuous) & required


def test_closing_asks_only_when_work_would_stop() -> None:
    asked: list[str] = []

    def no(text: str) -> bool:
        asked.append(text)
        return False

    done = make_job("done").start().finish(NOW)
    assert may_close([], no)
    assert may_close([done], no)
    assert not asked
    unfinished = [done, make_job("running").start(), make_job("waiting")]
    assert not may_close(unfinished, no)
    assert asked[0].startswith("Còn 2 file chưa bóc xong.")
    assert may_close(unfinished, lambda text: True)


def test_nobody_is_shutting_windows_down_right_now() -> None:
    assert not shutting_down()


class TestSave:
    @pytest.fixture
    def export(self) -> ExportTranscripts:
        jobs = MemoryJobs()
        job = make_job().start()
        jobs.add(job)
        jobs.record(job.advance(900), SEGMENT)
        jobs.update(job.advance(900).finish(NOW))
        return ExportTranscripts(jobs, {ExportFormat.TXT: TxtExporter()}, ZipArchiver())

    def test_writes_where_the_user_says(self, export: ExportTranscripts, tmp_path: Path) -> None:
        offered: list[str] = []

        def ask(name: str) -> Path:
            offered.append(name)
            return tmp_path / name

        page = PageApi(export, ask)
        assert page.save("a", "txt") == "saved"
        assert page.save(None, "txt") == "saved"
        assert offered == ["Bài giảng 04.txt", "Bóc Băng.zip"]
        assert (tmp_path / "Bài giảng 04.txt").read_text(encoding="utf-8") == "Xin chào, Sarah.\n"
        with zipfile.ZipFile(tmp_path / "Bóc Băng.zip") as archive:
            assert archive.namelist() == ["Bài giảng 04.txt"]

    def test_cancelled(self, export: ExportTranscripts) -> None:
        assert PageApi(export, lambda name: None).save("a", "txt") == "cancelled"

    def test_failures_reach_the_page_as_a_result(
        self, export: ExportTranscripts, tmp_path: Path
    ) -> None:
        # Writing to a folder fails the same way as writing to a file Word has open.
        page = PageApi(export, lambda name: tmp_path)
        assert page.save("a", "txt") == "failed"
        assert page.save("gone", "txt") == "failed"

        def broken_dialog(name: str) -> Path:
            raise RuntimeError("Windows could not open the dialog")

        assert PageApi(export, broken_dialog).save("a", "txt") == "failed"


def test_data_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("BOCBANG_DATA_DIR", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    assert paths.data_dir() == tmp_path / "BocBang"
    monkeypatch.setenv("BOCBANG_DATA_DIR", str(tmp_path / "other"))
    assert paths.data_dir() == tmp_path / "other"


def test_web_folder(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert paths.web_dir().parts[-3:] == ("apps", "web", "dist")
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert paths.web_dir() == tmp_path / "web"
