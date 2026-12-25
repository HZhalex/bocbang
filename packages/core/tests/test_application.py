import errno
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from itertools import count

import pytest

from bocbang_core.application.export_transcripts import ExportTranscripts, NothingToExport
from bocbang_core.application.manage_jobs import JobNotFound, ManageJobs
from bocbang_core.application.ports import (
    AudioPiece,
    CorruptDownload,
    DiskFull,
    EngineError,
    ExportFormat,
    JobRepository,
    NoAudioTrack,
    NoNetwork,
    UnreadableAudio,
)
from bocbang_core.application.prepare_model import ModelFailure, ModelPhase, PrepareModel
from bocbang_core.application.submit_file import SubmitFile
from bocbang_core.application.transcribe_queue import SpeedMeter, TranscribeQueue
from bocbang_core.domain.job import FailureReason, InvalidTransition, Job, JobStatus
from bocbang_core.domain.transcript import Transcript
from bocbang_core.testing.fakes import (
    MemoryJobs,
    MemorySources,
    ScriptedEngine,
    ScriptedModelStore,
    ScriptedReader,
)
from bocbang_core.testing.job_repository_contract import JobRepositoryContract

NOW = datetime(2026, 12, 25, tzinfo=UTC)


class TestMemoryJobs(JobRepositoryContract):
    def make(self) -> JobRepository:
        return MemoryJobs()


class World:
    """All use cases wired to the same fakes."""

    def __init__(self) -> None:
        ids, ticks = count(1), count()
        self.jobs = MemoryJobs()
        self.sources = MemorySources()
        self.reader = ScriptedReader()
        self.engine = ScriptedEngine()
        self.speed = SpeedMeter()
        self.awake: list[bool] = [False]
        self.submit = SubmitFile(
            self.jobs, self.sources, self.reader, lambda: NOW, lambda: f"job{next(ids)}"
        )
        self.queue = TranscribeQueue(
            self.jobs,
            self.sources,
            self.reader,
            self.engine,
            lambda: NOW,
            lambda: next(ticks) * 5.0,
            self.speed,
            self.keep_awake,
        )
        self.manage = ManageJobs(self.jobs, self.sources)

    @contextmanager
    def keep_awake(self) -> Iterator[None]:
        self.awake.append(True)
        try:
            yield
        finally:
            self.awake.append(False)

    def send(self, name: str = "talk.mp3") -> Job:
        upload = self.submit.begin(name)
        upload.write(b"audio")
        return upload.commit()

    def status(self, job_id: str) -> JobStatus:
        job = self.jobs.get(job_id)
        assert job is not None
        return job.status


@pytest.fixture
def world() -> World:
    return World()


class TestSubmit:
    def test_queues_and_keeps_the_audio(self, world: World) -> None:
        job = world.send(r"C:\music\talk.mp3")
        assert (job.file_name, job.status, job.duration_ms) == (
            "talk.mp3",
            JobStatus.QUEUED,
            90_000,
        )
        assert world.sources.files == {job.id: b"audio"}

    @pytest.mark.parametrize(
        ("error", "reason"),
        [
            (UnreadableAudio(), FailureReason.UNREADABLE_AUDIO),
            (NoAudioTrack(), FailureReason.NO_AUDIO_TRACK),
        ],
    )
    def test_bad_file_is_listed_with_its_reason(
        self, world: World, error: Exception, reason: FailureReason
    ) -> None:
        world.reader.error = error
        job = world.send()
        assert job.failure is reason
        assert world.jobs.all() == [job]
        assert world.sources.files == {}

    def test_aborted_upload_leaves_nothing(self, world: World) -> None:
        upload = world.submit.begin("talk.mp3")
        upload.write(b"half")
        upload.abort()
        assert world.jobs.all() == []
        assert world.sources.files == {}

    def test_aborting_works_on_a_full_disk(self, world: World) -> None:
        upload = world.submit.begin("talk.mp3")
        upload.write(b"half")

        def no_room() -> None:
            raise OSError(errno.ENOSPC, "No space left on device")

        close, upload._target.close = upload._target.close, no_room  # type: ignore[method-assign]
        upload.abort()
        close()
        assert world.jobs.all() == []


class TestQueue:
    def test_many_files_finish_in_order(self, world: World) -> None:
        sent = [world.send(f"{n}.mp3").id for n in range(3)]
        while world.queue.run_next():
            pass
        assert [world.status(job_id) for job_id in sent] == [JobStatus.DONE] * 3
        assert world.manage.read(sent[0])[0].text.startswith("This is piece 1.")
        assert world.sources.files == {}

    def test_one_failing_file_does_not_stop_the_rest(self, world: World) -> None:
        first, second = world.send(), world.send()

        def fail_first(piece: AudioPiece) -> None:
            if world.status(first.id) is JobStatus.RUNNING:
                raise EngineError

        world.engine.before = fail_first
        while world.queue.run_next():
            pass
        assert world.status(first.id) is JobStatus.FAILED
        assert world.status(second.id) is JobStatus.DONE

    @pytest.mark.parametrize(
        ("error", "reason", "audio_kept"),
        [
            (EngineError(), FailureReason.ENGINE_FAILED, True),
            (RuntimeError("bug"), FailureReason.ENGINE_FAILED, True),
            (UnreadableAudio(), FailureReason.UNREADABLE_AUDIO, False),
            (NoAudioTrack(), FailureReason.NO_AUDIO_TRACK, False),
            (FileNotFoundError(), FailureReason.SOURCE_MISSING, False),
        ],
    )
    def test_keeps_audio_only_when_retry_can_help(
        self, world: World, error: Exception, reason: FailureReason, audio_kept: bool
    ) -> None:
        job = world.send()
        world.reader.error = error
        world.queue.run_next()
        saved = world.jobs.get(job.id)
        assert saved is not None
        assert saved.failure is reason
        assert (job.id in world.sources.files) is audio_kept

    def test_retry_starts_the_text_again(self, world: World) -> None:
        job = world.send()
        world.engine.before = _raise_on_piece(2)
        world.queue.run_next()
        assert len(world.jobs.transcript(job.id).segments) == 1
        world.engine.before = lambda piece: None
        world.manage.retry(job.id)
        world.queue.run_next()
        assert world.status(job.id) is JobStatus.DONE
        assert len(world.jobs.transcript(job.id).segments) == 3

    def test_removing_a_running_file_stops_it(self, world: World) -> None:
        job = world.send()

        def remove_it(piece: AudioPiece) -> None:
            world.jobs.remove(job.id)

        world.engine.before = remove_it
        world.queue.run_next()
        assert len(world.engine.heard) == 1
        assert world.jobs.all() == []
        assert world.sources.files == {}

    def test_closing_the_app_midway_loses_no_file(self, world: World) -> None:
        job = world.send()
        world.queue.run_next(should_stop=lambda: len(world.engine.heard) == 1)
        assert world.status(job.id) is JobStatus.RUNNING
        world.queue.recover()
        assert world.status(job.id) is JobStatus.QUEUED
        assert world.jobs.transcript(job.id) == Transcript()
        world.queue.run_next()
        assert world.status(job.id) is JobStatus.DONE

    def test_recover_clears_audio_nobody_needs(self, world: World) -> None:
        done, can_retry, waiting = world.send(), world.send(), world.send()
        world.queue.run_next()
        world.engine.before = _raise_on_piece(1)
        world.queue.run_next()
        # The app closed right between saving the text and deleting the audio.
        world.sources.files[done.id] = b""
        world.sources.files["unknown"] = b""
        world.queue.recover()
        assert list(world.sources.files) == [can_retry.id, waiting.id]

    def test_measures_speed(self, world: World) -> None:
        assert world.speed.times_realtime is None
        world.send()
        world.queue.run_next()
        assert world.speed.times_realtime == pytest.approx(30 / 5)

    def test_empty_queue(self, world: World) -> None:
        assert not world.queue.run_next()

    def test_machine_stays_awake_only_while_a_file_is_running(self, world: World) -> None:
        world.queue.run_next()
        assert world.awake == [False]
        world.send()
        world.send()
        seen: list[bool] = []
        world.engine.before = lambda piece: seen.append(world.awake[-1])
        world.queue.run_next()
        assert all(seen)
        assert not world.awake[-1]
        world.engine.before = _raise_on_piece(1)
        world.queue.run_next()
        assert world.awake == [False, True, False, True, False]


class TestManage:
    def test_unknown_job(self, world: World) -> None:
        actions: list[Callable[[str], object]] = [
            world.manage.read,
            world.manage.retry,
            world.manage.remove,
        ]
        for action in actions:
            with pytest.raises(JobNotFound):
                action("nope")

    def test_cannot_retry_a_finished_file(self, world: World) -> None:
        job = world.send()
        world.queue.run_next()
        with pytest.raises(InvalidTransition):
            world.manage.retry(job.id)

    def test_remove_deletes_the_audio(self, world: World) -> None:
        world.manage.remove(world.send().id)
        assert world.sources.files == {}


class _TitleExporter:
    media_type = "text/plain"

    def render(self, title: str, transcript: Transcript) -> bytes:
        return title.encode()


class _ListArchiver:
    media_type = "application/zip"

    def pack(self, files: list[tuple[str, bytes]]) -> bytes:
        return "|".join(name for name, _ in files).encode()


class TestExport:
    def make(self, world: World) -> ExportTranscripts:
        return ExportTranscripts(
            world.jobs, dict.fromkeys(ExportFormat, _TitleExporter()), _ListArchiver()
        )

    def test_one(self, world: World) -> None:
        job = world.send("Bài giảng 04.mp3")
        world.queue.run_next()
        assert self.make(world).one(job.id, ExportFormat.DOCX).name == "Bài giảng 04.docx"

    def test_all_takes_only_finished_files_and_renames_repeats(self, world: World) -> None:
        for name in ("talk.mp3", "talk.wav", "waiting.mp3"):
            world.send(name)
        world.queue.run_next()
        world.queue.run_next()
        exported = self.make(world).all(ExportFormat.TXT)
        assert exported.content.decode() == "talk.txt|talk (2).txt"

    def test_nothing_finished(self, world: World) -> None:
        job = world.send()
        with pytest.raises(NothingToExport):
            self.make(world).all(ExportFormat.TXT)
        with pytest.raises(NothingToExport):
            self.make(world).one(job.id, ExportFormat.TXT)
        with pytest.raises(JobNotFound):
            self.make(world).one("nope", ExportFormat.TXT)


class TestPrepareModel:
    def test_already_there(self) -> None:
        assert PrepareModel(ScriptedModelStore(present=True)).ready

    def test_downloads(self) -> None:
        prepare = PrepareModel(ScriptedModelStore(present=False))
        assert prepare.state.phase is ModelPhase.MISSING
        prepare.run()
        assert prepare.ready
        assert prepare.state.received_bytes == 100

    def test_machine_stays_awake_during_the_download(self, world: World) -> None:
        PrepareModel(ScriptedModelStore(present=False), world.keep_awake).run()
        assert world.awake == [False, True, False]

    @pytest.mark.parametrize(
        ("error", "failure"),
        [
            (NoNetwork(), ModelFailure.NO_NETWORK),
            (DiskFull(), ModelFailure.DISK_FULL),
            (CorruptDownload(), ModelFailure.CORRUPT),
            (RuntimeError(), ModelFailure.UNKNOWN),
        ],
    )
    def test_failure_is_named_and_can_be_retried(
        self, error: Exception, failure: ModelFailure
    ) -> None:
        store = ScriptedModelStore(present=False, error=error)
        prepare = PrepareModel(store)
        prepare.run()
        assert prepare.state.failure is failure
        store.error = None
        prepare.run()
        assert prepare.ready


def _raise_on_piece(number: int) -> Callable[[AudioPiece], None]:
    calls = count(1)

    def before(piece: AudioPiece) -> None:
        if next(calls) == number:
            raise EngineError

    return before
