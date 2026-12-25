import hashlib
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from bocbang_adapters.model_store import http_model_store
from bocbang_adapters.model_store.catalog import COHERE_TRANSCRIBE_2, ModelFile
from bocbang_adapters.model_store.http_model_store import HttpModelStore
from bocbang_core.application.ports import CorruptDownload, DiskFull, NoNetwork

CONTENT = bytes(range(256)) * 20_000


@dataclass
class ModelServer:
    """Serves CONTENT. Each entry in ``cut_after`` drops one connection after that many bytes."""

    cut_after: list[int] = field(default_factory=list)
    supports_range: bool = True
    ranges: list[str | None] = field(default_factory=list)
    url: str = ""

    def handler(self) -> type[BaseHTTPRequestHandler]:
        plan = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                wanted = self.headers.get("Range")
                plan.ranges.append(wanted)
                offset = 0
                if wanted and plan.supports_range:
                    offset = int(wanted.removeprefix("bytes=").removesuffix("-"))
                body = CONTENT[offset:]
                self.send_response(206 if offset else 200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if plan.cut_after:
                    body = body[: plan.cut_after.pop(0)]
                self.wfile.write(body)

            def log_message(self, *args: object) -> None:
                pass

        return Handler


@pytest.fixture
def server() -> Iterator[ModelServer]:
    plan = ModelServer()
    http = ThreadingHTTPServer(("127.0.0.1", 0), plan.handler())
    plan.url = f"http://127.0.0.1:{http.server_port}/model.gguf"
    threading.Thread(target=http.serve_forever, args=(0.01,), daemon=True).start()
    yield plan
    http.shutdown()
    http.server_close()


def make(folder: Path, server: ModelServer, spare_bytes: int = 0) -> HttpModelStore:
    model = ModelFile("model.gguf", server.url, len(CONTENT), hashlib.sha256(CONTENT).hexdigest())
    return HttpModelStore(folder, model, sleep=lambda seconds: None, spare_bytes=spare_bytes)


def test_downloads_reports_and_verifies(tmp_path: Path, server: ModelServer) -> None:
    store = make(tmp_path / "models", server)
    progress: list[int] = []
    verified: list[bool] = []
    assert not store.installed()
    store.install(progress.append, lambda: verified.append(True))
    assert store.installed()
    assert store.path.read_bytes() == CONTENT
    assert progress == sorted(progress)
    assert progress[-1] == len(CONTENT)
    assert verified == [True]
    assert [path.name for path in store.path.parent.iterdir()] == ["model.gguf"]


def test_continues_after_lost_connections(tmp_path: Path, server: ModelServer) -> None:
    server.cut_after = [1_000_000, 2_000_000]
    store = make(tmp_path, server)
    store.install(lambda received: None, lambda: None)
    assert store.path.read_bytes() == CONTENT
    assert server.ranges == [None, "bytes=1000000-", "bytes=3000000-"]


def test_continues_after_the_app_was_closed(tmp_path: Path, server: ModelServer) -> None:
    (tmp_path / "model.gguf.part").write_bytes(CONTENT[:500])
    store = make(tmp_path, server)
    store.install(lambda received: None, lambda: None)
    assert store.path.read_bytes() == CONTENT
    assert server.ranges == ["bytes=500-"]


def test_starts_over_when_the_server_cannot_resume(tmp_path: Path, server: ModelServer) -> None:
    server.supports_range = False
    (tmp_path / "model.gguf.part").write_bytes(CONTENT[:500])
    store = make(tmp_path, server)
    store.install(lambda received: None, lambda: None)
    assert store.path.read_bytes() == CONTENT


def test_refuses_a_file_with_the_wrong_checksum(tmp_path: Path, server: ModelServer) -> None:
    (tmp_path / "model.gguf.part").write_bytes(b"x" * 500)
    store = make(tmp_path, server)
    with pytest.raises(CorruptDownload):
        store.install(lambda received: None, lambda: None)
    assert not store.installed()
    assert list(tmp_path.iterdir()) == []


def test_oversized_leftover_is_thrown_away(tmp_path: Path, server: ModelServer) -> None:
    (tmp_path / "model.gguf.part").write_bytes(CONTENT + b"extra")
    store = make(tmp_path, server)
    store.install(lambda received: None, lambda: None)
    assert store.path.read_bytes() == CONTENT


def test_waits_longer_each_time_then_gives_up(tmp_path: Path, server: ModelServer) -> None:
    server.cut_after = [0] * http_model_store.ATTEMPTS_WITHOUT_PROGRESS
    waits: list[float] = []
    model = make(tmp_path, server)._model
    store = HttpModelStore(tmp_path, model, sleep=waits.append, spare_bytes=0)
    with pytest.raises(NoNetwork):
        store.install(lambda received: None, lambda: None)
    assert len(waits) == http_model_store.ATTEMPTS_WITHOUT_PROGRESS - 1
    assert waits == sorted(set(waits))


def test_unreachable_server(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Windows takes two seconds to refuse a connection, so one attempt is enough here.
    monkeypatch.setattr(http_model_store, "ATTEMPTS_WITHOUT_PROGRESS", 1)
    model = replace(COHERE_TRANSCRIBE_2, url="http://127.0.0.1:9/model.gguf", size=10)
    with pytest.raises(NoNetwork):
        HttpModelStore(tmp_path, model, spare_bytes=0).install(lambda received: None, lambda: None)


def test_checks_free_space_first(tmp_path: Path, server: ModelServer) -> None:
    store = make(tmp_path, server, spare_bytes=10**18)
    with pytest.raises(DiskFull):
        store.install(lambda received: None, lambda: None)
    assert server.ranges == []


def test_catalog_is_pinned() -> None:
    assert COHERE_TRANSCRIBE_2.url.startswith("https://huggingface.co/")
    assert "/resolve/main/" not in COHERE_TRANSCRIBE_2.url
    assert len(COHERE_TRANSCRIBE_2.sha256) == 64
