"""Take in one audio file. Sending many files is many of these, so one bad file stops nothing."""

import contextlib
from collections.abc import Buffer
from typing import BinaryIO

from bocbang_core.application.ports import (
    AudioReader,
    Clock,
    JobRepository,
    NewId,
    NoAudioTrack,
    SourceStore,
    UnreadableAudio,
)
from bocbang_core.domain.file_names import clean_file_name
from bocbang_core.domain.job import FailureReason, Job


class SubmitFile:
    def __init__(
        self,
        jobs: JobRepository,
        sources: SourceStore,
        reader: AudioReader,
        clock: Clock,
        new_id: NewId,
    ) -> None:
        self._jobs = jobs
        self._sources = sources
        self._reader = reader
        self._clock = clock
        self._new_id = new_id

    def begin(self, file_name: str) -> "Upload":
        job_id = self._new_id()
        return Upload(self, job_id, clean_file_name(file_name), self._sources.create(job_id))

    def _commit(self, job_id: str, file_name: str) -> Job:
        now = self._clock()
        duration_ms: int | None = None
        failure: FailureReason | None = None
        try:
            duration_ms = self._reader.probe(self._sources.path(job_id))
        except UnreadableAudio:
            failure = FailureReason.UNREADABLE_AUDIO
        except NoAudioTrack:
            failure = FailureReason.NO_AUDIO_TRACK
        job = Job(id=job_id, file_name=file_name, created_at=now, duration_ms=duration_ms)
        if failure is not None:
            job = job.fail(failure, now)
            self._sources.delete(job_id)
        self._jobs.add(job)
        return job

    def _abort(self, job_id: str) -> None:
        self._sources.delete(job_id)


class Upload:
    """Bytes go straight to disk, so file size is limited only by free space."""

    def __init__(self, owner: SubmitFile, job_id: str, file_name: str, target: BinaryIO) -> None:
        self._owner = owner
        self._job_id = job_id
        self._file_name = file_name
        self._target = target

    def write(self, chunk: Buffer) -> None:
        self._target.write(chunk)

    def commit(self) -> Job:
        self._target.close()
        return self._owner._commit(self._job_id, self._file_name)

    def abort(self) -> None:
        # Closing writes out what is left, which fails once more on a full disk.
        with contextlib.suppress(OSError):
            self._target.close()
        self._owner._abort(self._job_id)
