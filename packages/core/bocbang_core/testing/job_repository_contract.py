"""Rules every JobRepository must follow. The fake and SQLite both run them."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from bocbang_core.application.ports import JobRepository
from bocbang_core.domain.job import FailureReason, Job, JobStatus
from bocbang_core.domain.transcript import Segment, Transcript, Word

NOW = datetime(2026, 12, 25, 8, 30, tzinfo=UTC)
SEGMENT = Segment(0, 900, "Xin chào, Sarah.", (Word(0, 300, "Xin"), Word(300, 900, "chào,")))


def make_job(job_id: str = "a", file_name: str = "Bài giảng 04.mp3") -> Job:
    return Job(id=job_id, file_name=file_name, created_at=NOW, duration_ms=60_000)


class JobRepositoryContract:
    def make(self) -> JobRepository:
        raise NotImplementedError

    def test_returns_what_was_added(self) -> None:
        jobs = self.make()
        jobs.add(make_job())
        assert jobs.get("a") == make_job()
        assert jobs.get("missing") is None

    def test_keeps_every_field_after_failure(self) -> None:
        jobs = self.make()
        jobs.add(make_job())
        failed = make_job().fail(FailureReason.ENGINE_FAILED, NOW + timedelta(minutes=1))
        assert jobs.update(failed)
        assert jobs.get("a") == failed

    def test_lists_and_serves_in_arrival_order(self) -> None:
        jobs = self.make()
        for job_id in ("c", "a", "b"):
            jobs.add(make_job(job_id))
        jobs.update(make_job("c").start())
        assert [job.id for job in jobs.all()] == ["c", "a", "b"]
        upcoming = jobs.next_queued()
        assert upcoming is not None
        assert upcoming.id == "a"

    def test_nothing_queued(self) -> None:
        assert self.make().next_queued() is None

    def test_records_progress_with_its_text(self) -> None:
        jobs = self.make()
        jobs.add(make_job())
        running = make_job().start().advance(900)
        assert jobs.record(running, SEGMENT)
        assert jobs.record(running.advance(1_800), replace(SEGMENT, start_ms=900, end_ms=1_800))
        saved = jobs.get("a")
        assert saved is not None
        assert saved.processed_ms == 1_800
        assert [segment.start_ms for segment in jobs.transcript("a").segments] == [0, 900]
        assert jobs.transcript("a").segments[0] == SEGMENT

    def test_restart_forgets_earlier_text(self) -> None:
        jobs = self.make()
        jobs.add(make_job())
        jobs.record(make_job().start(), SEGMENT)
        assert jobs.restart(make_job())
        assert jobs.transcript("a") == Transcript()

    def test_removed_job_accepts_nothing(self) -> None:
        jobs = self.make()
        jobs.add(make_job())
        jobs.record(make_job().start(), SEGMENT)
        assert jobs.remove("a")
        assert not jobs.remove("a")
        assert not jobs.update(make_job())
        assert not jobs.restart(make_job())
        assert not jobs.record(make_job().start(), SEGMENT)
        assert jobs.transcript("a") == Transcript()
        assert not [job for job in jobs.all() if job.status is JobStatus.QUEUED]
