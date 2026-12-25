"""One audio file on its way to becoming text."""

from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class FailureReason(StrEnum):
    UNREADABLE_AUDIO = "unreadable_audio"
    NO_AUDIO_TRACK = "no_audio_track"
    SOURCE_MISSING = "source_missing"
    ENGINE_FAILED = "engine_failed"

    @property
    def retryable(self) -> bool:
        """Running a broken file again gives the same error; an engine failure may pass."""
        return self is FailureReason.ENGINE_FAILED


class InvalidTransition(Exception):
    def __init__(self, status: JobStatus, action: str) -> None:
        super().__init__(f"cannot {action} a job that is {status}")


@dataclass(frozen=True, slots=True)
class Job:
    id: str
    file_name: str
    created_at: datetime
    status: JobStatus = JobStatus.QUEUED
    duration_ms: int | None = None
    processed_ms: int = 0
    failure: FailureReason | None = None
    finished_at: datetime | None = None

    @property
    def can_retry(self) -> bool:
        return self.failure is not None and self.failure.retryable

    def start(self) -> "Job":
        self._require("start", JobStatus.QUEUED)
        return replace(self, status=JobStatus.RUNNING, processed_ms=0)

    def advance(self, processed_ms: int) -> "Job":
        self._require("advance", JobStatus.RUNNING)
        return replace(self, processed_ms=max(self.processed_ms, processed_ms))

    def finish(self, at: datetime) -> "Job":
        """The decoded length replaces the header's, which some files get wrong."""
        self._require("finish", JobStatus.RUNNING)
        return replace(self, status=JobStatus.DONE, duration_ms=self.processed_ms, finished_at=at)

    def fail(self, reason: FailureReason, at: datetime) -> "Job":
        self._require("fail", JobStatus.QUEUED, JobStatus.RUNNING)
        return replace(self, status=JobStatus.FAILED, failure=reason, finished_at=at)

    def requeue(self) -> "Job":
        """Used to retry a failure, and to pick up a job the app was closed in the middle of."""
        if self.status is not JobStatus.RUNNING and not self.can_retry:
            raise InvalidTransition(self.status, "requeue")
        return replace(
            self, status=JobStatus.QUEUED, processed_ms=0, failure=None, finished_at=None
        )

    def _require(self, action: str, *allowed: JobStatus) -> None:
        if self.status not in allowed:
            raise InvalidTransition(self.status, action)
