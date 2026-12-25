"""Get the speech model onto this machine the first time the app opens."""

import logging
import threading
from contextlib import nullcontext
from dataclasses import dataclass, replace
from enum import StrEnum

from bocbang_core.application.ports import (
    CorruptDownload,
    DiskFull,
    KeepAwake,
    ModelStore,
    NoNetwork,
)

logger = logging.getLogger(__name__)


class ModelPhase(StrEnum):
    MISSING = "missing"
    DOWNLOADING = "downloading"
    VERIFYING = "verifying"
    READY = "ready"
    FAILED = "failed"


class ModelFailure(StrEnum):
    NO_NETWORK = "no_network"
    DISK_FULL = "disk_full"
    CORRUPT = "corrupt"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class ModelState:
    phase: ModelPhase
    received_bytes: int
    total_bytes: int
    failure: ModelFailure | None = None


class PrepareModel:
    def __init__(self, store: ModelStore, keep_awake: KeepAwake = nullcontext) -> None:
        self._store = store
        self._keep_awake = keep_awake
        self._lock = threading.Lock()
        phase = ModelPhase.READY if store.installed() else ModelPhase.MISSING
        self._state = ModelState(phase, 0, store.total_bytes)

    @property
    def state(self) -> ModelState:
        return self._state

    @property
    def ready(self) -> bool:
        return self._state.phase is ModelPhase.READY

    def run(self) -> None:
        """Block until the model is ready or has failed. A second call meanwhile does nothing."""
        with self._lock:
            if self._state.phase not in (ModelPhase.MISSING, ModelPhase.FAILED):
                return
            self._set(ModelPhase.DOWNLOADING)
        try:
            with self._keep_awake():
                self._store.install(self._on_progress, lambda: self._set(ModelPhase.VERIFYING))
        except NoNetwork:
            self._set(ModelPhase.FAILED, ModelFailure.NO_NETWORK)
        except DiskFull:
            self._set(ModelPhase.FAILED, ModelFailure.DISK_FULL)
        except CorruptDownload:
            self._set(ModelPhase.FAILED, ModelFailure.CORRUPT)
        except Exception:
            logger.exception("model install failed")
            self._set(ModelPhase.FAILED, ModelFailure.UNKNOWN)
        else:
            self._set(ModelPhase.READY)

    def _on_progress(self, received_bytes: int) -> None:
        self._state = replace(self._state, received_bytes=received_bytes)

    def _set(self, phase: ModelPhase, failure: ModelFailure | None = None) -> None:
        self._state = replace(self._state, phase=phase, failure=failure)
