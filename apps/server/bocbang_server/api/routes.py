"""HTTP in, use cases out. No rules live here."""

import errno
from urllib.parse import quote

from fastapi import APIRouter, HTTPException, Request, Response
from starlette.concurrency import run_in_threadpool

from bocbang_core.application.export_transcripts import ExportedFile, NothingToExport
from bocbang_core.application.manage_jobs import JobNotFound
from bocbang_core.application.ports import ExportFormat
from bocbang_core.domain.job import InvalidTransition
from bocbang_server.api.schemas import JobOut, ModelOut, ParagraphOut, StateOut
from bocbang_server.services import Services
from bocbang_server.worker import Worker


def make_router(services: Services, worker: Worker) -> APIRouter:
    router = APIRouter()

    @router.get("/state")
    def read_state() -> StateOut:
        """Everything the list needs, in one request the page repeats every second."""
        return StateOut(
            model=ModelOut.of(services.model.state),
            speed=services.speed.times_realtime,
            jobs=[JobOut.of(job) for job in services.manage.all()],
        )

    @router.post("/model/download", status_code=202)
    def download_model() -> None:
        worker.download_model()

    @router.post("/jobs", status_code=201)
    async def submit_file(name: str, request: Request) -> JobOut:
        """The body is the file itself, written to disk as it arrives."""
        upload = await run_in_threadpool(services.submit.begin, name)
        try:
            async for chunk in request.stream():
                await run_in_threadpool(upload.write, chunk)
        except BaseException as error:
            upload.abort()
            if isinstance(error, OSError) and error.errno == errno.ENOSPC:
                raise HTTPException(507, "disk_full") from error
            raise
        return JobOut.of(await run_in_threadpool(upload.commit))

    @router.get("/jobs/{job_id}/text")
    def read_text(job_id: str) -> list[ParagraphOut]:
        try:
            return [ParagraphOut.of(paragraph) for paragraph in services.manage.read(job_id)]
        except JobNotFound as error:
            raise HTTPException(404) from error

    @router.post("/jobs/{job_id}/retry")
    def retry(job_id: str) -> JobOut:
        try:
            return JobOut.of(services.manage.retry(job_id))
        except JobNotFound as error:
            raise HTTPException(404) from error
        except InvalidTransition as error:
            raise HTTPException(409) from error

    @router.delete("/jobs/{job_id}", status_code=204)
    def remove(job_id: str) -> None:
        try:
            services.manage.remove(job_id)
        except JobNotFound as error:
            raise HTTPException(404) from error

    @router.get("/jobs/{job_id}/export")
    def export_one(job_id: str, format: ExportFormat) -> Response:
        try:
            return _download(services.export.one(job_id, format))
        except JobNotFound as error:
            raise HTTPException(404) from error
        except NothingToExport as error:
            raise HTTPException(409) from error

    @router.get("/export")
    def export_all(format: ExportFormat) -> Response:
        try:
            return _download(services.export.all(format))
        except NothingToExport as error:
            raise HTTPException(409) from error

    return router


def _download(file: ExportedFile) -> Response:
    """``inline``, because the page saves the file itself.

    Download managers take over every answer marked ``attachment``, and the page gets nothing.
    """
    return Response(
        file.content,
        media_type=file.media_type,
        headers={"Content-Disposition": f"inline; filename*=UTF-8''{quote(file.name)}"},
    )
