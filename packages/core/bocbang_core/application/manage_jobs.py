"""Look at, retry and remove files in the list."""

from bocbang_core.application.ports import JobRepository, SourceStore
from bocbang_core.domain.job import Job
from bocbang_core.domain.layout import Paragraph, paragraphs


class JobNotFound(Exception):
    pass


class ManageJobs:
    def __init__(self, jobs: JobRepository, sources: SourceStore) -> None:
        self._jobs = jobs
        self._sources = sources

    def all(self) -> list[Job]:
        return self._jobs.all()

    def read(self, job_id: str) -> tuple[Paragraph, ...]:
        """Works for a file still being processed too, showing the text so far."""
        self._existing(job_id)
        return paragraphs(self._jobs.transcript(job_id))

    def retry(self, job_id: str) -> Job:
        job = self._existing(job_id).requeue()
        if not self._jobs.restart(job):
            raise JobNotFound(job_id)
        return job

    def remove(self, job_id: str) -> None:
        """A running file stops at its next piece, and the queue then deletes its audio."""
        if not self._jobs.remove(job_id):
            raise JobNotFound(job_id)
        self._sources.delete(job_id)

    def _existing(self, job_id: str) -> Job:
        job = self._jobs.get(job_id)
        if job is None:
            raise JobNotFound(job_id)
        return job
