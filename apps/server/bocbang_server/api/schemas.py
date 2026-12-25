"""JSON the web pages receive."""

from pydantic import BaseModel, ConfigDict
from pydantic.alias_generators import to_camel

from bocbang_core.application.prepare_model import ModelFailure, ModelPhase, ModelState
from bocbang_core.domain.job import FailureReason, Job, JobStatus
from bocbang_core.domain.layout import Paragraph


class _Json(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, populate_by_name=True, protected_namespaces=()
    )


class JobOut(_Json):
    id: str
    file_name: str
    status: JobStatus
    duration_ms: int | None
    processed_ms: int
    failure: FailureReason | None
    can_retry: bool

    @classmethod
    def of(cls, job: Job) -> "JobOut":
        return cls(
            id=job.id,
            file_name=job.file_name,
            status=job.status,
            duration_ms=job.duration_ms,
            processed_ms=job.processed_ms,
            failure=job.failure,
            can_retry=job.can_retry,
        )


class ModelOut(_Json):
    phase: ModelPhase
    received_bytes: int
    total_bytes: int
    failure: ModelFailure | None

    @classmethod
    def of(cls, state: ModelState) -> "ModelOut":
        return cls(
            phase=state.phase,
            received_bytes=state.received_bytes,
            total_bytes=state.total_bytes,
            failure=state.failure,
        )


class StateOut(_Json):
    model: ModelOut
    speed: float | None
    jobs: list[JobOut]


class ParagraphOut(_Json):
    start_ms: int
    text: str

    @classmethod
    def of(cls, paragraph: Paragraph) -> "ParagraphOut":
        return cls(start_ms=paragraph.start_ms, text=paragraph.text)
