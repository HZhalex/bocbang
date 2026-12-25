"""What the use cases need from the outside world. Adapters implement these."""

from collections.abc import Buffer, Callable, Iterator
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import BinaryIO, Protocol

from bocbang_core.domain.job import Job
from bocbang_core.domain.transcript import Segment, Transcript

type Clock = Callable[[], datetime]
type NewId = Callable[[], str]
# Holds the machine awake while the block runs. A long queue outlasts any idle timer.
type KeepAwake = Callable[[], AbstractContextManager[None]]


class UnreadableAudio(Exception):
    """The file is damaged or is not audio."""


class NoAudioTrack(Exception):
    """The file opened fine but has no sound in it."""


class EngineError(Exception):
    """The speech engine could not process a piece of audio."""


class NoNetwork(Exception):
    """The model server could not be reached."""


class DiskFull(Exception):
    """There is no room for the model."""


class CorruptDownload(Exception):
    """The downloaded model does not match its published checksum."""


@dataclass(frozen=True, slots=True)
class AudioPiece:
    """Mono 16 kHz float32 samples, short enough for the engine to take in one go."""

    start_ms: int
    end_ms: int
    samples: Buffer


class AudioReader(Protocol):
    def probe(self, path: Path) -> int | None:
        """Return the length in ms, or None when the file does not say.

        Raises UnreadableAudio or NoAudioTrack.
        """

    def pieces(self, path: Path) -> Iterator[AudioPiece]:
        """Decode lazily, so an hour of audio never sits in memory at once."""


class SpeechEngine(Protocol):
    def transcribe(self, piece: AudioPiece) -> Segment:
        """Times in the result are relative to the whole file. Raises EngineError."""


class JobRepository(Protocol):
    def add(self, job: Job) -> None: ...

    def get(self, job_id: str) -> Job | None: ...

    def all(self) -> list[Job]:
        """Oldest first."""

    def next_queued(self) -> Job | None: ...

    def update(self, job: Job) -> bool:
        """Return False when the job has been removed meanwhile."""

    def restart(self, job: Job) -> bool:
        """Like update, and forget any text from an earlier attempt."""

    def record(self, job: Job, segment: Segment) -> bool:
        """Save progress and its text together. Return False when the job has been removed."""

    def remove(self, job_id: str) -> bool: ...

    def transcript(self, job_id: str) -> Transcript: ...


class SourceStore(Protocol):
    """Keeps the uploaded audio until it has been transcribed."""

    def create(self, job_id: str) -> BinaryIO: ...

    def path(self, job_id: str) -> Path: ...

    def delete(self, job_id: str) -> None:
        """Do nothing when the file is gone or still being read."""

    def ids(self) -> list[str]: ...


class ExportFormat(StrEnum):
    TXT = "txt"
    DOCX = "docx"
    SRT = "srt"


class TranscriptExporter(Protocol):
    @property
    def media_type(self) -> str: ...

    def render(self, title: str, transcript: Transcript) -> bytes: ...


class Archiver(Protocol):
    @property
    def media_type(self) -> str: ...

    def pack(self, files: list[tuple[str, bytes]]) -> bytes: ...


class ModelStore(Protocol):
    @property
    def total_bytes(self) -> int: ...

    def installed(self) -> bool: ...

    def install(self, on_progress: Callable[[int], None], on_verify: Callable[[], None]) -> None:
        """Download or resume, then check. Raises NoNetwork, DiskFull or CorruptDownload."""
