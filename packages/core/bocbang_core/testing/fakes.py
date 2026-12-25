"""In-memory stand-ins for the ports, so tests need no model, disk or network."""

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path
from typing import BinaryIO

from bocbang_core.application.ports import AudioPiece
from bocbang_core.domain.job import Job, JobStatus
from bocbang_core.domain.transcript import Segment, Transcript, Word


class MemoryJobs:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._segments: dict[str, list[Segment]] = {}

    def add(self, job: Job) -> None:
        self._jobs[job.id] = job
        self._segments[job.id] = []

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def all(self) -> list[Job]:
        return list(self._jobs.values())

    def next_queued(self) -> Job | None:
        return next((job for job in self.all() if job.status is JobStatus.QUEUED), None)

    def update(self, job: Job) -> bool:
        if job.id not in self._jobs:
            return False
        self._jobs[job.id] = job
        return True

    def restart(self, job: Job) -> bool:
        if not self.update(job):
            return False
        self._segments[job.id] = []
        return True

    def record(self, job: Job, segment: Segment) -> bool:
        if not self.update(job):
            return False
        self._segments[job.id].append(segment)
        return True

    def remove(self, job_id: str) -> bool:
        self._segments.pop(job_id, None)
        return self._jobs.pop(job_id, None) is not None

    def transcript(self, job_id: str) -> Transcript:
        return Transcript(tuple(self._segments.get(job_id, [])))


class _KeptBytes(BytesIO):
    def __init__(self, on_close: Callable[[bytes], None]) -> None:
        super().__init__()
        self._on_close = on_close

    def close(self) -> None:
        if not self.closed:
            self._on_close(self.getvalue())
        super().close()


class MemorySources:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def create(self, job_id: str) -> BinaryIO:
        return _KeptBytes(lambda content: self.files.__setitem__(job_id, content))

    def path(self, job_id: str) -> Path:
        return Path(job_id)

    def delete(self, job_id: str) -> None:
        self.files.pop(job_id, None)

    def ids(self) -> list[str]:
        return list(self.files)


@dataclass
class ScriptedReader:
    """Yields ``count`` pieces of ``piece_ms`` each, or raises ``error``."""

    count: int = 3
    piece_ms: int = 30_000
    error: Exception | None = None

    def probe(self, path: Path) -> int | None:
        if self.error is not None:
            raise self.error
        return self.count * self.piece_ms

    def pieces(self, path: Path) -> Iterator[AudioPiece]:
        if self.error is not None:
            raise self.error
        for index in range(self.count):
            start = index * self.piece_ms
            yield AudioPiece(start, start + self.piece_ms, b"")


@dataclass
class ScriptedEngine:
    """Says one known sentence per piece. ``before`` runs first and may raise."""

    before: Callable[[AudioPiece], None] = lambda piece: None
    heard: list[AudioPiece] = field(default_factory=list)

    def transcribe(self, piece: AudioPiece) -> Segment:
        self.before(piece)
        self.heard.append(piece)
        texts = ["This", "is", "piece", f"{len(self.heard)}."]
        step = (piece.end_ms - piece.start_ms) // len(texts)
        words = tuple(
            Word(piece.start_ms + i * step, piece.start_ms + (i + 1) * step, text)
            for i, text in enumerate(texts)
        )
        return Segment(piece.start_ms, piece.end_ms, " ".join(texts), words)


@dataclass
class ScriptedModelStore:
    present: bool = True
    error: Exception | None = None
    total_bytes: int = 100

    def installed(self) -> bool:
        return self.present

    def install(self, on_progress: Callable[[int], None], on_verify: Callable[[], None]) -> None:
        on_progress(self.total_bytes // 2)
        if self.error is not None:
            raise self.error
        on_progress(self.total_bytes)
        on_verify()
        self.present = True
