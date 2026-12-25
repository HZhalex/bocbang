"""The one place where use cases meet their adapters."""

import time
from contextlib import nullcontext
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from bocbang_adapters.audio.pyav_reader import PyAvAudioReader
from bocbang_adapters.export.exporters import DocxExporter, SrtExporter, TxtExporter, ZipArchiver
from bocbang_adapters.model_store.catalog import COHERE_TRANSCRIBE_2
from bocbang_adapters.model_store.http_model_store import HttpModelStore
from bocbang_adapters.speech.transcribe_cpp_engine import TranscribeCppEngine
from bocbang_adapters.storage.file_sources import FileSources
from bocbang_adapters.storage.sqlite_jobs import SqliteJobs
from bocbang_core.application.export_transcripts import ExportTranscripts
from bocbang_core.application.manage_jobs import ManageJobs
from bocbang_core.application.ports import ExportFormat, KeepAwake, ModelStore, SpeechEngine
from bocbang_core.application.prepare_model import PrepareModel
from bocbang_core.application.submit_file import SubmitFile
from bocbang_core.application.transcribe_queue import SpeedMeter, TranscribeQueue


@dataclass(frozen=True, slots=True)
class Services:
    submit: SubmitFile
    manage: ManageJobs
    export: ExportTranscripts
    model: PrepareModel
    queue: TranscribeQueue
    speed: SpeedMeter


def build_services(
    data_dir: Path,
    engine: SpeechEngine | None = None,
    model_store: ModelStore | None = None,
    keep_awake: KeepAwake = nullcontext,
) -> Services:
    """Tests pass their own engine and model store; everything else is always the real thing."""
    downloaded = HttpModelStore(data_dir / "models", COHERE_TRANSCRIBE_2)
    jobs = SqliteJobs(data_dir / "bocbang.db")
    sources = FileSources(data_dir / "uploads")
    reader = PyAvAudioReader()
    speed = SpeedMeter()
    return Services(
        submit=SubmitFile(jobs, sources, reader, _now, lambda: uuid4().hex),
        manage=ManageJobs(jobs, sources),
        export=ExportTranscripts(
            jobs,
            {
                ExportFormat.TXT: TxtExporter(),
                ExportFormat.DOCX: DocxExporter(),
                ExportFormat.SRT: SrtExporter(),
            },
            ZipArchiver(),
        ),
        model=PrepareModel(model_store or downloaded, keep_awake),
        queue=TranscribeQueue(
            jobs,
            sources,
            reader,
            engine or TranscribeCppEngine(downloaded.path),
            _now,
            time.perf_counter,
            speed,
            keep_awake,
        ),
        speed=speed,
    )


def _now() -> datetime:
    return datetime.now(UTC)
