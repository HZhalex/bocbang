"""Work through the queue one file at a time.

One file already uses every CPU core. See docs/adr/0004 for the measurement.
"""

import logging
from collections import deque
from collections.abc import Callable
from contextlib import nullcontext

from bocbang_core.application.ports import (
    AudioReader,
    Clock,
    EngineError,
    JobRepository,
    KeepAwake,
    NoAudioTrack,
    SourceStore,
    SpeechEngine,
    UnreadableAudio,
)
from bocbang_core.domain.job import FailureReason, Job, JobStatus

logger = logging.getLogger(__name__)


class SpeedMeter:
    """How many seconds of audio this machine gets through per second, from recent pieces."""

    def __init__(self, keep: int = 10) -> None:
        self._pieces: deque[tuple[float, float]] = deque(maxlen=keep)

    def record(self, audio_seconds: float, wall_seconds: float) -> None:
        if wall_seconds > 0:
            self._pieces.append((audio_seconds, wall_seconds))

    @property
    def times_realtime(self) -> float | None:
        if not self._pieces:
            return None
        return sum(audio for audio, _ in self._pieces) / sum(wall for _, wall in self._pieces)


class TranscribeQueue:
    def __init__(
        self,
        jobs: JobRepository,
        sources: SourceStore,
        reader: AudioReader,
        engine: SpeechEngine,
        clock: Clock,
        timer: Callable[[], float],
        speed: SpeedMeter,
        keep_awake: KeepAwake = nullcontext,
    ) -> None:
        self._jobs = jobs
        self._sources = sources
        self._reader = reader
        self._engine = engine
        self._clock = clock
        self._timer = timer
        self._speed = speed
        self._keep_awake = keep_awake

    def recover(self) -> None:
        """Call once at start-up: the app may have been closed at any moment."""
        needed = set()
        for job in self._jobs.all():
            if job.status is JobStatus.RUNNING:
                self._jobs.restart(job.requeue())
            if job.status in (JobStatus.QUEUED, JobStatus.RUNNING) or job.can_retry:
                needed.add(job.id)
        for job_id in self._sources.ids():
            if job_id not in needed:
                self._sources.delete(job_id)

    def run_next(self, should_stop: Callable[[], bool] = lambda: False) -> bool:
        """Transcribe the oldest waiting file. Return False when nothing is waiting."""
        job = self._jobs.next_queued()
        if job is None:
            return False
        job = job.start()
        if not self._jobs.restart(job):
            return True
        failure: FailureReason | None = None
        try:
            with self._keep_awake():
                finished = self._transcribe(job, should_stop)
        except UnreadableAudio:
            failure = FailureReason.UNREADABLE_AUDIO
        except NoAudioTrack:
            failure = FailureReason.NO_AUDIO_TRACK
        except FileNotFoundError:
            failure = FailureReason.SOURCE_MISSING
        except EngineError:
            logger.exception("engine failed on job %s", job.id)
            failure = FailureReason.ENGINE_FAILED
        except Exception:
            # A surprise in one file must not take the rest of the batch down with it.
            logger.exception("unexpected error on job %s", job.id)
            failure = FailureReason.ENGINE_FAILED
        if failure is not None:
            kept = self._jobs.update(job.fail(failure, self._clock()))
            if not (kept and failure.retryable):
                self._sources.delete(job.id)
        elif finished:
            self._sources.delete(job.id)
        return True

    def _transcribe(self, job: Job, should_stop: Callable[[], bool]) -> bool:
        """Return False when interrupted by shutdown; the job is then picked up by recover."""
        for piece in self._reader.pieces(self._sources.path(job.id)):
            if should_stop():
                return False
            started = self._timer()
            segment = self._engine.transcribe(piece)
            self._speed.record((piece.end_ms - piece.start_ms) / 1000, self._timer() - started)
            job = job.advance(piece.end_ms)
            if not self._jobs.record(job, segment):
                return True
        self._jobs.update(job.finish(self._clock()))
        return True
