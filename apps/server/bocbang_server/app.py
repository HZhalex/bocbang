"""Puts the API, the worker and the web pages into one application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from bocbang_server.api.guard import LocalOnly
from bocbang_server.api.routes import make_router
from bocbang_server.services import Services
from bocbang_server.worker import Worker

# Not worth waiting longer: a file that is not finished starts again anyway.
STOP_SECONDS = 0.5


def create_app(services: Services, web_dir: Path | None = None) -> FastAPI:
    worker = Worker(services.model, services.queue)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Before the first upload, because it also deletes audio that no job needs.
        services.queue.recover()
        worker.start()
        yield
        worker.stop(STOP_SECONDS)

    app = FastAPI(title="Bóc Băng", lifespan=lifespan, docs_url=None, redoc_url=None)
    app.add_middleware(LocalOnly)
    app.include_router(make_router(services, worker), prefix="/api")
    if web_dir is not None:
        app.mount("/", StaticFiles(directory=web_dir, html=True))
    return app
