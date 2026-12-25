import math
import struct
import time
import wave
import zipfile
from collections.abc import Callable, Iterator
from io import BytesIO
from pathlib import Path
from threading import Event
from typing import Any
from urllib.parse import unquote

import pytest
from fastapi.testclient import TestClient

from bocbang_core.application.ports import AudioPiece, EngineError, NoNetwork
from bocbang_core.testing.fakes import ScriptedEngine, ScriptedModelStore
from bocbang_server.app import create_app
from bocbang_server.services import build_services

LOCAL = {"X-BocBang": "1"}


def tone(seconds: float) -> bytes:
    output = BytesIO()
    with wave.open(output, "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(16_000)
        count = int(16_000 * seconds)
        file.writeframes(
            struct.pack(f"<{count}h", *(int(9_000 * math.sin(i / 6)) for i in range(count)))
        )
    return output.getvalue()


SHORT = tone(1)


class App:
    """Real database, disk and audio decoding; only the model is scripted."""

    def __init__(self, folder: Path, store: ScriptedModelStore | None = None) -> None:
        self.folder = folder
        self.engine = ScriptedEngine()
        self.store = store or ScriptedModelStore()
        self.client = self.open()

    def open(self) -> TestClient:
        web = self.folder / "web"
        web.mkdir(exist_ok=True)
        (web / "index.html").write_text("<title>Bóc Băng</title>", encoding="utf-8")
        services = build_services(self.folder / "data", self.engine, self.store)
        return TestClient(create_app(services, web), base_url="http://127.0.0.1", headers=LOCAL)

    def send(self, name: str, content: bytes = SHORT) -> dict[str, Any]:
        response = self.client.post("/api/jobs", params={"name": name}, content=content)
        assert response.status_code == 201
        body: dict[str, Any] = response.json()
        return body

    def state(self) -> dict[str, Any]:
        body: dict[str, Any] = self.client.get("/api/state").json()
        return body

    def wait(self, condition: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            state = self.state()
            if condition(state):
                return state
            time.sleep(0.02)
        raise AssertionError(f"timed out: {self.state()}")

    def wait_all_done(self) -> dict[str, Any]:
        return self.wait(lambda s: all(job["status"] == "done" for job in s["jobs"]))

    def uploads(self) -> list[Path]:
        return list((self.folder / "data" / "uploads").iterdir())


@pytest.fixture
def app(tmp_path: Path) -> Iterator[App]:
    app = App(tmp_path)
    with app.client:
        yield app


def test_a_batch_from_upload_to_zip(app: App) -> None:
    for name in ("Bài giảng 04.mp3", "talk.wav", "talk.m4a"):
        app.send(name)
    state = app.wait_all_done()
    assert [job["fileName"] for job in state["jobs"]] == [
        "Bài giảng 04.mp3",
        "talk.wav",
        "talk.m4a",
    ]
    assert state["speed"] > 0
    # The audio is deleted right after the file is marked as done, not before.
    app.wait(lambda s: app.uploads() == [])

    job_id = state["jobs"][0]["id"]
    text = app.client.get(f"/api/jobs/{job_id}/text").json()
    assert text == [{"startMs": 0, "text": "This is piece 1."}]

    one = app.client.get(f"/api/jobs/{job_id}/export", params={"format": "txt"})
    assert one.text == "This is piece 1.\r\n"
    # Marked "attachment", download managers would take the file away from the page.
    assert (
        unquote(one.headers["content-disposition"]) == "inline; filename*=UTF-8''Bài giảng 04.txt"
    )

    for kind in ("txt", "docx", "srt"):
        packed = app.client.get("/api/export", params={"format": kind})
        with zipfile.ZipFile(BytesIO(packed.content)) as archive:
            assert archive.namelist() == [
                f"Bài giảng 04.{kind}",
                f"talk.{kind}",
                f"talk (2).{kind}",
            ]


def test_a_bad_file_is_reported_and_the_rest_continue(app: App) -> None:
    bad = app.send("broken.mp3", b"not audio")
    assert (bad["status"], bad["failure"], bad["canRetry"]) == ("failed", "unreadable_audio", False)
    good = app.send("good.wav")
    app.wait(lambda s: s["jobs"][1]["status"] == "done")
    assert app.client.post(f"/api/jobs/{bad['id']}/retry").status_code == 409
    assert app.client.get(f"/api/jobs/{good['id']}/text").status_code == 200


def test_retry_after_an_engine_failure(app: App) -> None:
    def fail(piece: AudioPiece) -> None:
        raise EngineError

    app.engine.before = fail
    job = app.send("talk.wav")
    state = app.wait(lambda s: s["jobs"][0]["status"] == "failed")
    assert state["jobs"][0]["canRetry"]
    app.engine.before = lambda piece: None
    assert app.client.post(f"/api/jobs/{job['id']}/retry").json()["status"] == "queued"
    app.wait_all_done()


def test_text_grows_while_running_and_removal_stops_it(app: App) -> None:
    reached, release = Event(), Event()

    def hold_second_piece(piece: AudioPiece) -> None:
        if piece.start_ms > 0:
            reached.set()
            release.wait(10)

    app.engine.before = hold_second_piece
    job = app.send("long.wav", tone(80))
    assert reached.wait(10)
    running = app.state()["jobs"][0]
    assert running["status"] == "running"
    assert 0 < running["processedMs"] < running["durationMs"]
    assert app.client.get(f"/api/jobs/{job['id']}/text").json()[0]["text"] == "This is piece 1."
    assert app.client.get(f"/api/jobs/{job['id']}/export?format=txt").status_code == 409

    assert app.client.delete(f"/api/jobs/{job['id']}").status_code == 204
    assert app.state()["jobs"] == []
    release.set()
    app.wait(lambda s: app.uploads() == [])
    assert len(app.engine.heard) == 2


def test_the_list_survives_a_restart(tmp_path: Path) -> None:
    app = App(tmp_path, ScriptedModelStore(present=False, error=NoNetwork()))
    with app.client:
        app.wait(lambda s: s["model"]["phase"] == "failed")
        app.send("talk.wav")
        assert app.state()["jobs"][0]["status"] == "queued"
    app.store.present = True
    app.client = app.open()
    with app.client:
        app.wait_all_done()


def test_files_can_be_added_while_the_model_is_missing(tmp_path: Path) -> None:
    app = App(tmp_path, ScriptedModelStore(present=False, error=NoNetwork()))
    with app.client:
        model = app.wait(lambda s: s["model"]["phase"] == "failed")["model"]
        assert model == {
            "phase": "failed",
            "receivedBytes": 50,
            "totalBytes": 100,
            "failure": "no_network",
        }
        app.send("talk.wav")
        app.store.error = None
        assert app.client.post("/api/model/download").status_code == 202
        app.wait_all_done()


def test_full_disk_is_named(app: App, monkeypatch: pytest.MonkeyPatch) -> None:
    def full(self: object, chunk: bytes) -> None:
        raise OSError(28, "No space left on device")

    monkeypatch.setattr("bocbang_core.application.submit_file.Upload.write", full)
    response = app.client.post("/api/jobs", params={"name": "a.wav"}, content=SHORT)
    assert (response.status_code, response.json()["detail"]) == (507, "disk_full")
    assert app.state()["jobs"] == []
    assert app.uploads() == []


def test_unknown_ids_and_empty_export(app: App) -> None:
    assert app.client.get("/api/jobs/nope/text").status_code == 404
    assert app.client.get("/api/jobs/nope/export?format=txt").status_code == 404
    assert app.client.post("/api/jobs/nope/retry").status_code == 404
    assert app.client.delete("/api/jobs/nope").status_code == 404
    assert app.client.get("/api/export?format=txt").status_code == 409
    assert app.client.get("/api/export?format=exe").status_code == 422


def test_other_websites_cannot_use_the_app(app: App) -> None:
    job = app.send("talk.wav")
    stranger = TestClient(app.client.app, base_url="http://127.0.0.1")
    assert stranger.post("/api/jobs?name=x.mp3", content=b"x").status_code == 403
    assert stranger.delete(f"/api/jobs/{job['id']}").status_code == 403
    rebound = TestClient(app.client.app, base_url="http://evil.example", headers=LOCAL)
    assert rebound.get("/api/state").status_code == 403
    assert "access-control-allow-origin" not in app.client.get("/api/state").headers


def test_serves_the_web_pages(app: App) -> None:
    assert "Bóc Băng" in app.client.get("/").text
