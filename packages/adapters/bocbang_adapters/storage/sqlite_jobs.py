"""Keeps the list and the text across restarts, in one SQLite file."""

import json
import sqlite3
import threading
from datetime import datetime
from pathlib import Path

from bocbang_core.domain.job import FailureReason, Job, JobStatus
from bocbang_core.domain.transcript import Segment, Transcript, Word

_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    position     INTEGER PRIMARY KEY AUTOINCREMENT,
    id           TEXT NOT NULL UNIQUE,
    file_name    TEXT NOT NULL,
    created_at   TEXT NOT NULL,
    status       TEXT NOT NULL,
    duration_ms  INTEGER,
    processed_ms INTEGER NOT NULL,
    failure      TEXT,
    finished_at  TEXT
);
CREATE TABLE IF NOT EXISTS segments (
    job_id   TEXT NOT NULL REFERENCES jobs (id) ON DELETE CASCADE,
    start_ms INTEGER NOT NULL,
    end_ms   INTEGER NOT NULL,
    text     TEXT NOT NULL,
    words    TEXT NOT NULL,
    PRIMARY KEY (job_id, start_ms)
) WITHOUT ROWID;
"""
_COLUMNS = "id, file_name, created_at, status, duration_ms, processed_ms, failure, finished_at"

type _Row = tuple[str, str, str, str, int | None, int, str | None, str | None]


class SqliteJobs:
    """One connection guarded by a lock: the API and the queue live on different threads."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode = WAL")
        self._db.execute("PRAGMA foreign_keys = ON")
        self._db.executescript(_SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._db.close()

    def add(self, job: Job) -> None:
        with self._lock, self._db:
            self._db.execute(
                f"INSERT INTO jobs ({_COLUMNS}) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",  # noqa: S608
                _to_row(job),
            )

    def get(self, job_id: str) -> Job | None:
        return self._one("WHERE id = ?", job_id)

    def all(self) -> list[Job]:
        with self._lock:
            rows = self._db.execute(
                f"SELECT {_COLUMNS} FROM jobs ORDER BY position"  # noqa: S608
            ).fetchall()
        return [_to_job(row) for row in rows]

    def next_queued(self) -> Job | None:
        return self._one("WHERE status = ? ORDER BY position LIMIT 1", JobStatus.QUEUED)

    def update(self, job: Job) -> bool:
        with self._lock, self._db:
            return self._write(job)

    def restart(self, job: Job) -> bool:
        with self._lock, self._db:
            self._db.execute("DELETE FROM segments WHERE job_id = ?", (job.id,))
            return self._write(job)

    def record(self, job: Job, segment: Segment) -> bool:
        words = [(word.start_ms, word.end_ms, word.text) for word in segment.words]
        with self._lock, self._db:
            if not self._write(job):
                return False
            self._db.execute(
                "INSERT INTO segments (job_id, start_ms, end_ms, text, words) "
                "VALUES (?, ?, ?, ?, ?)",
                (
                    job.id,
                    segment.start_ms,
                    segment.end_ms,
                    segment.text,
                    json.dumps(words, ensure_ascii=False),
                ),
            )
            return True

    def remove(self, job_id: str) -> bool:
        with self._lock, self._db:
            return self._db.execute("DELETE FROM jobs WHERE id = ?", (job_id,)).rowcount > 0

    def transcript(self, job_id: str) -> Transcript:
        with self._lock:
            rows = self._db.execute(
                "SELECT start_ms, end_ms, text, words FROM segments "
                "WHERE job_id = ? ORDER BY start_ms",
                (job_id,),
            ).fetchall()
        return Transcript(
            tuple(
                Segment(start, end, text, tuple(Word(*word) for word in json.loads(words)))
                for start, end, text, words in rows
            )
        )

    def _one(self, where: str, value: str) -> Job | None:
        with self._lock:
            row = self._db.execute(
                f"SELECT {_COLUMNS} FROM jobs {where}",  # noqa: S608
                (value,),
            ).fetchone()
        return None if row is None else _to_job(row)

    def _write(self, job: Job) -> bool:
        """Name and arrival never change, so only the rest is written."""
        cursor = self._db.execute(
            "UPDATE jobs SET status = ?, duration_ms = ?, processed_ms = ?, failure = ?, "
            "finished_at = ? WHERE id = ?",
            (*_to_row(job)[3:], job.id),
        )
        return cursor.rowcount > 0


def _to_row(job: Job) -> _Row:
    return (
        job.id,
        job.file_name,
        job.created_at.isoformat(),
        job.status,
        job.duration_ms,
        job.processed_ms,
        job.failure,
        job.finished_at.isoformat() if job.finished_at else None,
    )


def _to_job(row: _Row) -> Job:
    job_id, file_name, created_at, status, duration_ms, processed_ms, failure, finished_at = row
    return Job(
        id=job_id,
        file_name=file_name,
        created_at=datetime.fromisoformat(created_at),
        status=JobStatus(status),
        duration_ms=duration_ms,
        processed_ms=processed_ms,
        failure=FailureReason(failure) if failure else None,
        finished_at=datetime.fromisoformat(finished_at) if finished_at else None,
    )
