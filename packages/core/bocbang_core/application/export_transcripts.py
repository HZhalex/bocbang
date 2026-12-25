"""Hand finished text back as files."""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PurePath

from bocbang_core.application.manage_jobs import JobNotFound
from bocbang_core.application.ports import (
    Archiver,
    ExportFormat,
    JobRepository,
    TranscriptExporter,
)
from bocbang_core.domain.file_names import unique_names
from bocbang_core.domain.job import JobStatus

ARCHIVE_NAME = "Bóc Băng.zip"


class NothingToExport(Exception):
    pass


@dataclass(frozen=True, slots=True)
class ExportedFile:
    name: str
    media_type: str
    content: bytes


class ExportTranscripts:
    def __init__(
        self,
        jobs: JobRepository,
        exporters: Mapping[ExportFormat, TranscriptExporter],
        archiver: Archiver,
    ) -> None:
        self._jobs = jobs
        self._exporters = exporters
        self._archiver = archiver

    def one(self, job_id: str, export_format: ExportFormat) -> ExportedFile:
        job = self._jobs.get(job_id)
        if job is None:
            raise JobNotFound(job_id)
        if job.status is not JobStatus.DONE:
            raise NothingToExport(job_id)
        exporter = self._exporters[export_format]
        title = PurePath(job.file_name).stem
        content = exporter.render(title, self._jobs.transcript(job_id))
        return ExportedFile(f"{title}.{export_format}", exporter.media_type, content)

    def all(self, export_format: ExportFormat) -> ExportedFile:
        done = [job.id for job in self._jobs.all() if job.status is JobStatus.DONE]
        if not done:
            raise NothingToExport
        files = [self.one(job_id, export_format) for job_id in done]
        names = unique_names(file.name for file in files)
        packed = self._archiver.pack(
            [(name, file.content) for name, file in zip(names, files, strict=True)]
        )
        return ExportedFile(ARCHIVE_NAME, self._archiver.media_type, packed)
