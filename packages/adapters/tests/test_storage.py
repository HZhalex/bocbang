from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from bocbang_adapters.storage.file_sources import FileSources
from bocbang_adapters.storage.sqlite_jobs import SqliteJobs
from bocbang_core.domain.transcript import Segment
from bocbang_core.testing.job_repository_contract import (
    SEGMENT,
    JobRepositoryContract,
    make_job,
)


class TestSqliteJobs(JobRepositoryContract):
    @pytest.fixture(autouse=True)
    def _folder(self, tmp_path: Path) -> Iterator[None]:
        self._path = tmp_path / "new folder" / "bocbang.db"
        self._opened: list[SqliteJobs] = []
        yield
        for jobs in self._opened:
            jobs.close()

    def make(self) -> SqliteJobs:
        jobs = SqliteJobs(self._path)
        self._opened.append(jobs)
        return jobs

    def test_survives_a_restart(self) -> None:
        first = self.make()
        first.add(make_job())
        running = make_job().start().advance(900)
        first.record(running, SEGMENT)
        first.close()
        second = self.make()
        assert second.all() == [running]
        assert second.transcript("a").segments == (SEGMENT,)

    def test_api_and_queue_threads_together(self) -> None:
        jobs = self.make()
        jobs.add(make_job())
        running = make_job().start()

        def write(index: int) -> bool:
            jobs.get("a")
            return jobs.record(running, Segment(index, index + 1, str(index)))

        with ThreadPoolExecutor(8) as pool:
            assert all(pool.map(write, range(200)))
        assert len(jobs.transcript("a").segments) == 200


class TestFileSources:
    def test_round_trip(self, tmp_path: Path) -> None:
        sources = FileSources(tmp_path / "uploads")
        with sources.create("a") as file:
            file.write(b"sound")
        assert sources.path("a").read_bytes() == b"sound"
        assert sources.ids() == ["a"]
        sources.delete("a")
        sources.delete("a")
        assert sources.ids() == []

    def test_a_file_in_use_is_left_for_later(self, tmp_path: Path) -> None:
        sources = FileSources(tmp_path)
        with sources.create("a"):
            sources.delete("a")
        sources.delete("a")
        assert sources.ids() == []
